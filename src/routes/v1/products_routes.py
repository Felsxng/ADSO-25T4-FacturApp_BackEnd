from flask import Blueprint, jsonify, request
from src.models.products import Products
from src.models.categories import Categories
from src.models.users import Role  # NCFC: roles used by role_required
from src.utils.auth import token_required, role_required  # NCFC: role_required added

products_bp = Blueprint('products_v1', __name__, url_prefix='/api/v1')

@products_bp.route('/products', methods=['GET'])
@token_required  # NCFC: requires a valid token
@role_required(Role.ADMIN, Role.SELLER)  # NCFC: ADMIN and SELLER can list products
def get_products():    
    page = request.args.get('page', default=1, type=int)
    per_page = request.args.get('per_page', default=3, type=int)  # Set default per_page to 3
    products, total_products = Products.get_paginated(page=page, per_page=per_page)
    total_pages = (total_products + per_page - 1) // per_page  # Calculate total pages based on per_page=3
    return jsonify({
        'data':
                [{
                'id': product.id,
                'name': product.name,
                'description': product.description,
                'price': product.price,
                'stock': product.stock,
                'category_id': product.category_id,
                'active': product.active
            } for product in products],
            'meta': {
                'page': page,
                'per_page': per_page,
                'total_pages': total_pages,
                'total_products': total_products,
                'has_next': page < total_pages,
                'has_prev': page > 1
            }
        }
    ), 200

@products_bp.route('/products/<int:product_id>', methods=['GET'])
@token_required  # NCFC: requires a valid token
@role_required(Role.ADMIN, Role.SELLER)  # NCFC: ADMIN and SELLER can see a product
def get_product_by_id(product_id):
    product = Products.get_by_id(product_id)
    if product:
        return jsonify({
            'id': product.id,
            'name': product.name,
            'description': product.description,
            'price': product.price,
            'stock': product.stock,
            'category_id': product.category_id,
            'active': product.active
        })
    else:
        return jsonify({'success': False,
                         'message': 'Product not found'}), 404

@products_bp.route('/products', methods=['POST'])
@token_required  # NCFC: requires a valid token
@role_required(Role.ADMIN)  # NCFC: only ADMIN can create products
def post_products():
    data = request.get_json()
    name = data.get('name')
    description = data.get('description')
    price = data.get('price')
    stock = data.get('stock', 0)
    category_id = data.get('category_id')
    errors = {}
    if not name:
        errors['name'] = 'name is required' 
    else:
        existing_product = Products.get_by_name(name)
        if existing_product:
            errors['name'] = 'name must be unique'
    if not price:
        errors['price'] = 'price is required'
    else:
        try:
            price = float(price)
            if price < 0:
                errors['price'] = 'price must be a non-negative number'
        except ValueError:
            errors['price'] = 'price must be a number'    
    if not category_id:
        errors['category_id'] = 'category_id is required'
    if errors:    
        return jsonify({ 'success': False,
                         'message': 'Errors in data validation',
                         'validation-errors': errors
                       }), 400    
    new_product = Products(name=name, description=description, price=price, stock=stock, category_id=category_id)    
    Products.save(new_product)
    return jsonify({
        'id': new_product.id,
        'name': new_product.name,
        'description': new_product.description,
        'price': new_product.price,
        'stock': new_product.stock,
        'category_id': new_product.category_id,
        'active': new_product.active
    }), 201

@products_bp.route('/products/<int:product_id>', methods=['PUT'])
@token_required  # NCFC: requires a valid token
@role_required(Role.ADMIN)  # NCFC: only ADMIN can update products
def put_products(product_id):
    product = Products.get_by_id(product_id)
    if not product:
        return jsonify({'success': False,
                         'message': 'Product not found'}), 404
    data = request.get_json(silent=True) or {}
    name = data.get('name')
    description = data.get('description')
    price = data.get('price')
    stock = data.get('stock')
    category_id = data.get('category_id')
    errors = {}

    # R1: primero se valida TODO sin tocar el objeto product
    if name is not None and name != product.name and Products.get_by_name(name):
        errors['name'] = 'name must be unique'

    if price is not None:
        price, error = validate_non_negative_number(price, 'price')
        if error:
            errors['price'] = error

    if stock is not None:
        stock, error = validate_non_negative_number(stock, 'stock')
        if error:
            errors['stock'] = error

    if category_id is not None and not Categories.get_by_id(category_id):
        errors['category_id'] = 'category_id does not exist'

    if errors:
        # el producto sigue intacto: no se asignó nada
        return jsonify({ 'success': False,
                         'message': 'Errors in data validation',
                         'validation-errors': errors
                       }), 400

    # Solo si no hay errores se asignan los campos que llegaron
    if name is not None:
        product.name = name
    if description is not None:
        product.description = description
    if price is not None:
        product.price = price
    if stock is not None:
        product.stock = stock
    if category_id is not None:
        product.category_id = category_id

    Products.update(product)
    return jsonify(product_to_dict(product)), 200


def validate_non_negative_number(value, field):
    """Convierte value a número. Devuelve (numero, None) o (None, mensaje de error)."""
    if isinstance(value, bool):
        return None, f'{field} must be a number'
    try:
        number = float(value)
    except (ValueError, TypeError):
        return None, f'{field} must be a number'
    if number < 0:
        return None, f'{field} must be a non-negative number'
    return number, None


def product_to_dict(product):
    return {
        'id': product.id,
        'name': product.name,
        'description': product.description,
        'price': product.price,
        'stock': product.stock,
        'category_id': product.category_id,
        'active': product.active
    }
