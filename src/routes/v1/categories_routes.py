from flask import Blueprint, jsonify, request

from src.models.categories import Categories
from src.models.users import Role
from src.utils.auth import token_required, role_required

categories_bp = Blueprint('categories_v1', __name__, url_prefix='/api/v1')


@categories_bp.route('/categories', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_categories():
    return jsonify({'data': [c.to_dict() for c in Categories.get_all()]}), 200


@categories_bp.route('/categories', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def create_category():
    """Crear categoría (se necesita al menos una para crear productos)."""
    data = request.get_json(silent=True) or {}
    name = data.get('name')
    if not name or not str(name).strip():
        return jsonify({'success': False, 'message': 'Errors in data validation',
                        'validation-errors': {'name': 'name is required'}}), 400
    if Categories.get_by_name(str(name).strip()):
        return jsonify({'success': False, 'message': 'Errors in data validation',
                        'validation-errors': {'name': 'name must be unique'}}), 400
    category = Categories(name=str(name).strip(), description=data.get('description'))
    category.save()
    return jsonify(category.to_dict()), 201
