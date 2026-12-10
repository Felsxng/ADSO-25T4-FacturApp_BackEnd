from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException
from src.models import Base, engine, session
from src.models.categories import Categories
from src.models.products import Products
from src.models.users import Users
from src.models.clients import Clients
from src.models.invoices import Invoices
from src.models.invoice_details import InvoiceDetails

from src.routes import register_routes


app = Flask(__name__)
app.json.sort_keys = False  # el JSON sale en el mismo orden de los ejemplos del backlog

register_routes(app)  # Register the routes with the Flask app

# NCFC: HS256 needs a key of at least 32 characters (PyJWT warns with shorter keys).
# Change this to a secure key in production
app.config['JWT_SECRET_KEY'] = 'facturapp-adso-25t4-dev-secret-key-change-me'

Base.metadata.create_all(engine)

@app.teardown_request
def close_session(exception=None):
    # Cierra la sesión de la base al terminar cada petición.
    # Sin esto, MySQL (REPEATABLE READ) deja abierta la transacción y la API
    # sigue viendo datos viejos: por ejemplo, un rol cambiado en phpMyAdmin.
    session.close()


@app.errorhandler(Exception)
def handle_unexpected_error(error):
    # Los errores HTTP normales (404, 405...) se devuelven igual que siempre
    if isinstance(error, HTTPException):
        return error
    # Cualquier otro error: se deshace la transacción, se registra en el log
    # y se responde en JSON con la causa (en vez de la página HTML genérica)
    session.rollback()
    app.logger.exception(error)
    return jsonify({'success': False,
                    'message': 'Internal server error',
                    'error': f'{type(error).__name__}: {error}'}), 500


@app.route('/')
def health():
    return {
        'success': True,
        'message': 'API is running'
    }


if __name__ == '__main__':
    app.run(debug=True)
