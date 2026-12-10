from flask import Blueprint, jsonify, request, g

from src.models.clients import Clients
from src.models.invoices import Invoices
from src.models.users import Users, Role
from src.utils.auth import token_required, role_required

invoices_bp = Blueprint('invoices_v1', __name__, url_prefix='/api/v1')


def is_valid_id(value):
    """Un id debe ser un entero (True/False no cuentan)."""
    return isinstance(value, int) and not isinstance(value, bool)


def validate_client_id(client_id, errors):
    if client_id is None:
        errors['client_id'] = 'client_id is required'
        return
    client = Clients.get_by_id(client_id) if is_valid_id(client_id) else None
    if not client:
        errors['client_id'] = 'client_id does not exist'
    elif client.active != 1:
        errors['client_id'] = 'client must be active'


def validate_user_id(user_id, errors):
    if user_id is None:
        errors['user_id'] = 'user_id is required'
        return
    seller = Users.get_by_id(user_id) if is_valid_id(user_id) else None
    if not seller:
        errors['user_id'] = 'user_id does not exist'
    elif seller.active != 1:
        errors['user_id'] = 'user must be active'
    elif seller.role != Role.SELLER:
        errors['user_id'] = 'user must have SELLER role'
    # un SELLER solo puede crear facturas a su propio nombre
    elif g.current_user.role == Role.SELLER and user_id != g.current_user.id:
        errors['user_id'] = 'SELLER can only create invoices with their own user_id'


def validation_error(errors):
    return jsonify({'success': False,
                    'message': 'Errors in data validation',
                    'validation-errors': errors}), 400


def not_found():
    return jsonify({'success': False, 'message': 'Invoice not found'}), 404


# ---------------------------------------------------------------- HU2004

@invoices_bp.route('/invoices', methods=['POST'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def post_invoices():
    data = request.get_json(silent=True) or {}
    client_id = data.get('client_id')
    user_id = data.get('user_id')
    # total, completed, date y active se ignoran: los asigna el servidor

    errors = {}
    validate_client_id(client_id, errors)
    validate_user_id(user_id, errors)
    if errors:
        return validation_error(errors)

    new_invoice = Invoices(client_id=client_id, user_id=user_id)
    new_invoice.save()
    return jsonify(new_invoice.to_dict()), 201


@invoices_bp.route('/invoices', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_invoices():
    page = request.args.get('page', default=1, type=int)
    per_page = request.args.get('per_page', default=3, type=int)
    invoices, total_invoices = Invoices.get_paginated(page=page, per_page=per_page)
    total_pages = (total_invoices + per_page - 1) // per_page
    return jsonify({
        'data': [invoice.to_dict() for invoice in invoices],
        'meta': {
            'page': page,
            'per_page': per_page,
            'total_pages': total_pages,
            'total_invoices': total_invoices,
            'has_next': page < total_pages,
            'has_prev': page > 1
        }
    }), 200


@invoices_bp.route('/invoices/<int:invoice_id>', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_invoice_by_id(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return not_found()
    return jsonify(invoice.to_dict()), 200
