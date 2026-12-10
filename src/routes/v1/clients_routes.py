from flask import Blueprint, jsonify, request

from src.models.clients import Clients, DocumentType
from src.models.users import Role
from src.utils.auth import token_required, role_required

clients_bp = Blueprint('clients_v1', __name__, url_prefix='/api/v1')

DOCUMENT_TYPES = [t.value for t in DocumentType]  # ['CC', 'NIT', 'CE']


def validate_client(data, client=None):
    """
    Valida los datos de un cliente y devuelve el diccionario de errores.
    client = None  -> POST: los campos obligatorios deben llegar.
    client = obj   -> PUT: solo se valida cada campo que llega, con la misma regla del POST.
    """
    errors = {}
    creating = client is None

    if creating or 'document_type' in data:
        document_type = data.get('document_type')
        if not document_type:
            errors['document_type'] = 'document_type is required'
        elif document_type not in DOCUMENT_TYPES:
            errors['document_type'] = 'document_type must be one of: ' + ', '.join(DOCUMENT_TYPES)

    if creating or 'document_number' in data:
        document_number = data.get('document_number')
        if not document_number:
            errors['document_number'] = 'document_number is required'
        else:
            document_number = str(document_number)
            # en el PUT solo se compara con otros clientes si el documento cambió
            changed = creating or document_number != client.document_number
            if changed and Clients.get_by_document_number(document_number):
                errors['document_number'] = 'document_number must be unique'

    if creating or 'name' in data:
        if not data.get('name'):
            errors['name'] = 'name is required'

    email = data.get('email')
    if email and '@' not in str(email):
        errors['email'] = 'email is not valid'

    if not creating and 'active' in data:
        active = data.get('active')
        # R2: el 0 es un valor válido, por eso no se usa "if active:"
        if isinstance(active, bool) or active not in (0, 1):
            errors['active'] = 'active must be 0 or 1'

    return errors


def validation_error(errors):
    return jsonify({'success': False,
                    'message': 'Errors in data validation',
                    'validation-errors': errors}), 400


@clients_bp.route('/clients', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_clients():
    page = request.args.get('page', default=1, type=int)
    per_page = request.args.get('per_page', default=3, type=int)
    clients, total_clients = Clients.get_paginated(page=page, per_page=per_page)
    total_pages = (total_clients + per_page - 1) // per_page
    return jsonify({
        'data': [client.to_dict() for client in clients],
        'meta': {
            'page': page,
            'per_page': per_page,
            'total_pages': total_pages,
            'total_clients': total_clients,
            'has_next': page < total_pages,
            'has_prev': page > 1
        }
    }), 200


@clients_bp.route('/clients/<int:client_id>', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_client_by_id(client_id):
    client = Clients.get_by_id(client_id)
    if not client:
        return jsonify({'success': False, 'message': 'Client not found'}), 404
    return jsonify(client.to_dict()), 200


@clients_bp.route('/clients', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def post_clients():
    data = request.get_json(silent=True) or {}
    errors = validate_client(data)
    if errors:
        return validation_error(errors)

    new_client = Clients(
        document_type=data.get('document_type'),
        document_number=str(data.get('document_number')),
        name=data.get('name'),
        email=data.get('email'),
        phone=data.get('phone'),
        address=data.get('address')
    )
    new_client.save()
    return jsonify(new_client.to_dict()), 201


@clients_bp.route('/clients/<int:client_id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def put_clients(client_id):
    client = Clients.get_by_id(client_id)
    if not client:
        return jsonify({'success': False, 'message': 'Client not found'}), 404

    data = request.get_json(silent=True) or {}
    # R1: validar todo antes de tocar el cliente
    errors = validate_client(data, client)
    if errors:
        return validation_error(errors)

    # Asignar solo los campos que llegaron
    if 'document_type' in data:
        client.document_type = data['document_type']
    if 'document_number' in data:
        client.document_number = str(data['document_number'])
    for field in ('name', 'email', 'phone', 'address', 'active'):
        if field in data:
            setattr(client, field, data[field])

    client.update()
    return jsonify(client.to_dict()), 200
