from flask import Blueprint, jsonify, request

from src.models.invoices import Invoices
from src.models.invoice_details import InvoiceDetails
from src.models.products import Products
from src.models.users import Role
from src.utils.auth import token_required, role_required

invoice_details_bp = Blueprint('invoice_details_v1', __name__, url_prefix='/api/v1')


def validate_quantity(quantity):
    """Devuelve (cantidad, None) o (None, mensaje de error)."""
    # R2: obligatorio se valida con is None; el 0 se evalúa con "mayor que 0"
    if quantity is None:
        return None, 'quantity is required'
    if isinstance(quantity, bool):
        return None, 'quantity must be a number'
    try:
        quantity = float(quantity)
    except (ValueError, TypeError):
        return None, 'quantity must be a number'
    if quantity <= 0:
        return None, 'quantity must be greater than 0'
    return quantity, None


def validation_error(errors):
    return jsonify({'success': False,
                    'message': 'Errors in data validation',
                    'validation-errors': errors}), 400


def check_can_modify(invoice):
    """409 si la factura está cancelada o completada (en ese orden)."""
    if invoice.active == 0:
        return jsonify({'success': False, 'message': 'Invoice is cancelled and cannot be modified'}), 409
    if invoice.completed:
        return jsonify({'success': False, 'message': 'Invoice is completed and cannot be modified'}), 409
    return None


def invoice_not_found():
    return jsonify({'success': False, 'message': 'Invoice not found'}), 404


def detail_not_found():
    return jsonify({'success': False, 'message': 'Invoice detail not found'}), 404


def find_detail(invoice, detail_id):
    """El detalle debe existir y pertenecer a la factura de la URL."""
    detail = InvoiceDetails.get_by_id(detail_id)
    if not detail or detail.invoice_id != invoice.id:
        return None
    return detail


# ---------------------------------------------------------------- HU2005

@invoice_details_bp.route('/invoices/<int:invoice_id>/details', methods=['POST'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def post_invoice_details(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return invoice_not_found()
    error_409 = check_can_modify(invoice)
    if error_409:
        return error_409

    data = request.get_json(silent=True) or {}
    product_id = data.get('product_id')
    # unit_price no se recibe: se toma del producto

    errors = {}
    product = None
    if product_id is None:
        errors['product_id'] = 'product_id is required'
    else:
        product = Products.get_by_id(product_id) if isinstance(product_id, int) and not isinstance(product_id, bool) else None
        if not product:
            errors['product_id'] = 'product_id does not exist'
        elif product.active != 1:
            errors['product_id'] = 'product must be active'

    quantity, error = validate_quantity(data.get('quantity'))
    if error:
        errors['quantity'] = error

    # el stock solo se valida si el producto y la cantidad son válidos
    if not errors and quantity > product.stock:
        errors['quantity'] = f'not enough stock, available: {product.stock}'

    if errors:
        return validation_error(errors)

    detail = InvoiceDetails.get_by_invoice_and_product(invoice.id, product.id)
    if detail:
        # ya estaba: se suma la cantidad y se conserva el precio original
        detail.quantity = detail.quantity + quantity
        status = 200
    else:
        detail = InvoiceDetails(invoice_id=invoice.id, product_id=product.id,
                                quantity=quantity, unit_price=product.price)
        status = 201

    product.stock = product.stock - quantity
    invoice.total = round(invoice.total + quantity * detail.unit_price, 2)

    # R4: un solo commit al final (guarda detalle, stock y total juntos)
    if status == 201:
        detail.save()
    else:
        detail.update()
    return jsonify(detail.to_dict()), status


@invoice_details_bp.route('/invoices/<int:invoice_id>/details', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_invoice_details(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return invoice_not_found()
    return jsonify({
        'invoice_id': invoice.id,
        'total': invoice.total,
        'data': [detail.to_dict() for detail in InvoiceDetails.get_by_invoice(invoice.id)]
    }), 200


# ---------------------------------------------------------------- HU2006

@invoice_details_bp.route('/invoices/<int:invoice_id>/details/<int:detail_id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def put_invoice_details(invoice_id, detail_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return invoice_not_found()
    detail = find_detail(invoice, detail_id)
    if not detail:
        return detail_not_found()
    error_409 = check_can_modify(invoice)
    if error_409:
        return error_409

    data = request.get_json(silent=True) or {}
    quantity, error = validate_quantity(data.get('quantity'))
    if error:
        return validation_error({'quantity': error})

    product = Products.get_by_id(detail.product_id)
    # positiva si aumenta, negativa si disminuye
    difference = quantity - detail.quantity
    if difference > 0 and difference > product.stock:
        return validation_error({'quantity': f'not enough stock, available: {product.stock}'})

    product.stock = product.stock - difference
    invoice.total = round(invoice.total + difference * detail.unit_price, 2)
    detail.quantity = quantity
    detail.update()  # R4
    return jsonify(detail.to_dict()), 200


@invoice_details_bp.route('/invoices/<int:invoice_id>/details/<int:detail_id>', methods=['DELETE'])
@token_required
@role_required(Role.ADMIN)
def delete_invoice_details(invoice_id, detail_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return invoice_not_found()
    detail = find_detail(invoice, detail_id)
    if not detail:
        return detail_not_found()
    error_409 = check_can_modify(invoice)
    if error_409:
        return error_409

    product = Products.get_by_id(detail.product_id)
    product.stock = product.stock + detail.quantity
    invoice.total = round(invoice.total - detail.quantity * detail.unit_price, 2)
    detail.delete()  # borra el detalle y guarda stock y total en el mismo commit
    return jsonify({'success': True, 'message': 'Invoice detail deleted'}), 200
