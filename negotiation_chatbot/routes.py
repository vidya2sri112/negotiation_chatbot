import logging
import uuid
from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_required, current_user
from extensions import db  # Changed from 'from app import db' to avoid circular import
from models import User, ChatSession, Message, Product
from nlp_model import NegotiationEngine

# Create main blueprint
main = Blueprint('main', __name__)

# Initialize negotiation engine
negotiation_engine = NegotiationEngine()

@main.route('/')
def index():
    """Main page - redirect to login or chat"""
    if current_user.is_authenticated:
        return redirect(url_for('main.chat'))
    return redirect(url_for('auth.login'))

@main.route('/chat')
@login_required
def chat():
    """Main chat interface"""
    return render_template('chat.html')

@main.route('/api/chat', methods=['POST'])
@login_required
def api_chat():
    """Handle text-based chat messages"""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'error': 'Message is required'}), 400

        user_message = data.get('message', '').strip()
        session_id = data.get('session_id')

        if not user_message:
            return jsonify({'error': 'Message cannot be empty'}), 400

        chat_session = get_or_create_session(session_id, current_user.id)

        user_msg = Message(
            session_id=chat_session.id,
            sender='user',
            message_text=user_message,
            is_voice_input=False
        )
        db.session.add(user_msg)

        response_data = negotiation_engine.process_message(user_message)

        user_msg.intent = response_data.get('intent')
        user_msg.sentiment_score = response_data.get('sentiment', {}).get('score')
        user_msg.sentiment_label = response_data.get('sentiment', {}).get('label')
        user_msg.offer_price = response_data.get('offered_price')

        bot_response = response_data.get('response', 'I apologize, I could not process your message.')
        bot_msg = Message(
            session_id=chat_session.id,
            sender='bot',
            message_text=bot_response,
            is_voice_input=False
        )
        db.session.add(bot_msg)

        db.session.commit()

        return jsonify({
            'response': bot_response,
            'session_id': chat_session.session_id,
            'intent': response_data.get('intent'),
            'sentiment': response_data.get('sentiment'),
            'offered_price': response_data.get('offered_price')
        })

    except Exception as e:
        logging.error(f"Error in chat endpoint: {e}")
        db.session.rollback()
        return jsonify({'error': 'An error occurred while processing your message'}), 500

@main.route('/api/session/<session_id>/messages', methods=['GET'])
@login_required
def get_messages(session_id):
    """Get all messages for a session"""
    try:
        chat_session = ChatSession.query.filter_by(
            session_id=session_id,
            user_id=current_user.id
        ).first()

        if not chat_session:
            return jsonify({'error': 'Session not found'}), 404

        messages = Message.query.filter_by(session_id=chat_session.id).order_by(Message.timestamp).all()

        return jsonify({
            'messages': [msg.to_dict() for msg in messages],
            'session_id': session_id
        })

    except Exception as e:
        logging.error(f"Error getting messages: {e}")
        return jsonify({'error': 'An error occurred while fetching messages'}), 500

@main.route('/api/products', methods=['GET'])
@login_required
def get_products():
    """Get list of available products"""
    try:
        products = Product.query.all()
        product_list = [{
            'id': product.id,
            'name': product.name,
            'base_price': product.base_price,
            'category': product.category,
            'description': product.description
        } for product in products]

        return jsonify({'products': product_list})

    except Exception as e:
        logging.error(f"Error getting products: {e}")
        return jsonify({'error': 'An error occurred while fetching products'}), 500

@main.route('/api/start_negotiation', methods=['POST'])
@login_required
def start_negotiation():
    """Start negotiation for a specific product"""
    try:
        data = request.get_json()

        if not data or 'product_name' not in data or 'base_price' not in data:
            return jsonify({'error': 'Product name and base price are required'}), 400

        product_name = data.get('product_name')
        base_price = float(data.get('base_price'))
        min_price = data.get('min_price', base_price * 0.7)
        session_id = data.get('session_id')

        chat_session = get_or_create_session(session_id, current_user.id)

        chat_session.product_name = product_name
        chat_session.initial_price = base_price

        welcome_message = negotiation_engine.start_negotiation(product_name, base_price, min_price)

        bot_msg = Message(
            session_id=chat_session.id,
            sender='bot',
            message_text=welcome_message,
            is_voice_input=False
        )
        db.session.add(bot_msg)
        db.session.commit()

        return jsonify({
            'message': welcome_message,
            'session_id': chat_session.session_id,
            'product_name': product_name,
            'base_price': base_price
        })

    except Exception as e:
        logging.error(f"Error starting negotiation: {e}")
        db.session.rollback()
        return jsonify({'error': 'An error occurred while starting negotiation'}), 500

def get_or_create_session(session_id=None, user_id=None):
    """Get existing session or create a new one"""
    if session_id and user_id:
        chat_session = ChatSession.query.filter_by(
            session_id=session_id,
            user_id=user_id
        ).first()
        if chat_session:
            return chat_session

    new_session_id = str(uuid.uuid4())

    chat_session = ChatSession(
        user_id=user_id or current_user.id,
        session_id=new_session_id,
        status='active'
    )

    db.session.add(chat_session)
    db.session.flush()  # Get the session ID

    return chat_session
