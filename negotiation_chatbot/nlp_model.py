import pandas as pd
import numpy as np
import re
import logging
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import SVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import os

class NegotiationNLP:
    def __init__(self):
        self.intent_classifier = None
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
        self.vectorizer = TfidfVectorizer(max_features=1000, stop_words='english')
        self.is_trained = False
        self.load_training_data()
        self.train_model()
    
    def load_training_data(self):
        """Load training data from CSV file"""
        try:
            data_path = os.path.join('data', 'training_data.csv')
            if os.path.exists(data_path):
                self.training_data = pd.read_csv(data_path)
                logging.info(f"Loaded {len(self.training_data)} training samples")
            else:
                logging.warning("Training data file not found, using default data")
                self.create_default_training_data()
        except Exception as e:
            logging.error(f"Error loading training data: {e}")
            self.create_default_training_data()
    
    def create_default_training_data(self):
        """Create default training data if file doesn't exist"""
        training_samples = [
            # Greeting intents
            ("hello", "greeting"),
            ("hi there", "greeting"),
            ("good morning", "greeting"),
            ("hey", "greeting"),
            ("howdy", "greeting"),
            
            # Price inquiry intents
            ("what's the price", "price_inquiry"),
            ("how much does it cost", "price_inquiry"),
            ("what's the cost", "price_inquiry"),
            ("price please", "price_inquiry"),
            ("how much for this", "price_inquiry"),
            
            # Negotiation intents
            ("can you give me a discount", "negotiate_discount"),
            ("that's too expensive", "negotiate_price"),
            ("can we negotiate", "negotiate_general"),
            ("lower the price", "negotiate_price"),
            ("best price", "negotiate_best_price"),
            ("final offer", "negotiate_final"),
            ("can you do better", "negotiate_better"),
            ("is that your best price", "negotiate_best_price"),
            
            # Price offers
            ("I'll pay 100", "price_offer"),
            ("how about 50 dollars", "price_offer"),
            ("I can offer 200", "price_offer"),
            ("would you take 150", "price_offer"),
            ("my budget is 75", "price_offer"),
            
            # Agreement intents
            ("deal", "agreement"),
            ("okay I'll take it", "agreement"),
            ("sounds good", "agreement"),
            ("I agree", "agreement"),
            ("yes please", "agreement"),
            
            # Rejection intents
            ("no thanks", "rejection"),
            ("too expensive", "rejection"),
            ("not interested", "rejection"),
            ("I'll pass", "rejection"),
            ("no deal", "rejection"),
            
            # Information requests
            ("tell me more", "info_request"),
            ("what features does it have", "info_request"),
            ("can you describe it", "info_request"),
            ("more details please", "info_request"),
            
            # Farewell intents
            ("goodbye", "farewell"),
            ("bye", "farewell"),
            ("see you later", "farewell"),
            ("thanks anyway", "farewell"),
        ]
        
        self.training_data = pd.DataFrame(training_samples, columns=['text', 'intent'])
        logging.info(f"Created default training data with {len(self.training_data)} samples")
    
    def preprocess_text(self, text):
        """Clean and preprocess text"""
        if not isinstance(text, str):
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters except spaces and numbers
        text = re.sub(r'[^a-zA-Z0-9\s]', '', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def train_model(self):
        """Train the intent classification model"""
        try:
            if len(self.training_data) == 0:
                logging.error("No training data available")
                return
            
            # Preprocess training texts
            X = self.training_data['text'].apply(self.preprocess_text)
            y = self.training_data['intent']
            
            # Create pipeline with TF-IDF vectorizer and Multinomial Naive Bayes
            self.intent_classifier = Pipeline([
                ('tfidf', TfidfVectorizer(max_features=1000, stop_words='english')),
                ('classifier', MultinomialNB(alpha=0.1))
            ])
            
            # Train the model
            self.intent_classifier.fit(X, y)
            self.is_trained = True
            
            logging.info("Intent classification model trained successfully")
            
        except Exception as e:
            logging.error(f"Error training model: {e}")
            self.is_trained = False
    
    def classify_intent(self, text):
        """Classify the intent of user input"""
        if not self.is_trained or not text:
            return "unknown"
        
        try:
            preprocessed_text = self.preprocess_text(text)
            intent = self.intent_classifier.predict([preprocessed_text])[0]
            
            # Get confidence scores
            probabilities = self.intent_classifier.predict_proba([preprocessed_text])[0]
            confidence = max(probabilities)
            
            # Return unknown if confidence is too low
            if confidence < 0.3:
                return "unknown"
            
            return intent
            
        except Exception as e:
            logging.error(f"Error classifying intent: {e}")
            return "unknown"
    
    def analyze_sentiment(self, text):
        """Analyze sentiment of user input"""
        if not text:
            return {"score": 0.0, "label": "neutral"}
        
        try:
            scores = self.sentiment_analyzer.polarity_scores(text)
            compound_score = scores['compound']
            
            # Determine sentiment label
            if compound_score >= 0.05:
                label = "positive"
            elif compound_score <= -0.05:
                label = "negative"
            else:
                label = "neutral"
            
            return {
                "score": compound_score,
                "label": label,
                "scores": scores
            }
            
        except Exception as e:
            logging.error(f"Error analyzing sentiment: {e}")
            return {"score": 0.0, "label": "neutral"}
    
    def extract_price(self, text):
        """Extract price/number from text"""
        if not text:
            return None
        
        try:
            # Look for price patterns
            price_patterns = [
                r'\$(\d+(?:\.\d{2})?)',  # $100, $99.99
                r'(\d+(?:\.\d{2})?)\s*dollars?',  # 100 dollars
                r'(\d+(?:\.\d{2})?)\s*bucks?',  # 100 bucks
                r'(\d+(?:\.\d{2})?)\s*USD',  # 100 USD
                r'\b(\d+(?:\.\d{2})?)\b',  # any number
            ]
            
            for pattern in price_patterns:
                matches = re.findall(pattern, text.lower())
                if matches:
                    try:
                        return float(matches[0])
                    except ValueError:
                        continue
            
            return None
            
        except Exception as e:
            logging.error(f"Error extracting price: {e}")
            return None

class NegotiationEngine:
    def __init__(self):
        self.nlp = NegotiationNLP()
        self.current_product = None
        self.current_price = None
        self.min_price = None
        self.negotiation_rounds = 0
        self.max_rounds = 5
    
    def start_negotiation(self, product_name, base_price, min_price=None):
        """Start a new negotiation session"""
        self.current_product = product_name
        self.current_price = base_price
        self.min_price = min_price or (base_price * 0.7)  # 30% discount max
        self.negotiation_rounds = 0
        
        return f"Great! I can offer you the {product_name} for ${base_price:.2f}. What do you think?"
    
    def process_message(self, user_message):
        """Process user message and generate appropriate response"""
        if not user_message:
            return "I didn't catch that. Could you please repeat?"
        
        # Analyze the message
        intent = self.nlp.classify_intent(user_message)
        sentiment = self.nlp.analyze_sentiment(user_message)
        offered_price = self.nlp.extract_price(user_message)
        
        # Generate response based on intent
        response = self.generate_response(intent, sentiment, offered_price, user_message)
        
        return {
            "response": response,
            "intent": intent,
            "sentiment": sentiment,
            "offered_price": offered_price
        }
    
    def generate_response(self, intent, sentiment, offered_price, original_message):
        """Generate appropriate response based on intent and context"""
        
        if intent == "greeting":
            return "Hello! Welcome to our store. What product are you interested in today?"
        
        elif intent == "price_inquiry":
            if self.current_product and self.current_price:
                return f"The {self.current_product} is priced at ${self.current_price:.2f}. Would you like to negotiate?"
            else:
                return "What product are you interested in? I'd be happy to discuss pricing."
        
        elif intent == "price_offer" and offered_price is not None:
            return self.handle_price_offer(offered_price, sentiment)
        
        elif intent in ["negotiate_discount", "negotiate_price", "negotiate_general"]:
            return self.handle_negotiation_request(sentiment)
        
        elif intent == "negotiate_best_price":
            if self.current_price and self.min_price:
                discount_price = self.current_price * 0.9  # 10% discount
                best_price = max(discount_price, self.min_price)
                return f"My best price for the {self.current_product} would be ${best_price:.2f}. That's really the lowest I can go."
            else:
                return "Let me know what product you're interested in and I'll give you my best price."
        
        elif intent == "agreement":
            if self.current_price and self.current_product:
                return f"Excellent! So we have a deal on the {self.current_product} for ${self.current_price:.2f}. Thank you for your business!"
            else:
                return "Great! What would you like to purchase?"
        
        elif intent == "rejection":
            return "I understand. If you change your mind or want to discuss other options, I'm here to help."
        
        elif intent == "info_request":
            if self.current_product:
                return f"The {self.current_product} is a high-quality item with great features. Would you like to know anything specific about it?"
            else:
                return "What product would you like to know more about?"
        
        elif intent == "farewell":
            return "Thank you for visiting! Have a great day and feel free to come back anytime."
        
        else:
            # Handle unknown intent with helpful response
            if offered_price is not None:
                return self.handle_price_offer(offered_price, sentiment)
            elif "product" in original_message.lower() or "item" in original_message.lower():
                return "What specific product are you interested in? I'd be happy to help you with pricing."
            else:
                return "I'm here to help you with pricing and negotiations. What product are you interested in?"
    
    def handle_price_offer(self, offered_price, sentiment):
        """Handle when user offers a specific price"""
        if not self.current_price or not self.min_price:
            return f"I see you're thinking around ${offered_price:.2f}. What product are you interested in?"
        
        self.negotiation_rounds += 1
        
        if offered_price >= self.current_price:
            return f"That's even better than my asking price! Deal at ${offered_price:.2f}!"
        
        elif offered_price >= self.min_price:
            # Accept the offer
            self.current_price = offered_price
            return f"You drive a hard bargain! I can do ${offered_price:.2f}. Do we have a deal?"
        
        elif offered_price >= self.min_price * 0.9:
            # Counter with minimum price
            return f"${offered_price:.2f} is quite low. The best I can do is ${self.min_price:.2f}. What do you say?"
        
        else:
            # Offer is too low
            if self.negotiation_rounds >= self.max_rounds:
                return f"I appreciate your interest, but ${offered_price:.2f} is too low. My final offer is ${self.min_price:.2f}."
            else:
                counter_offer = max(offered_price * 1.2, self.min_price)
                counter_offer = min(counter_offer, self.current_price * 0.95)
                return f"${offered_price:.2f} is lower than I can accept. How about ${counter_offer:.2f}?"
    
    def handle_negotiation_request(self, sentiment):
        """Handle general negotiation requests"""
        if not self.current_price or not self.min_price:
            return "I'd be happy to negotiate! What product are you interested in?"
        
        if sentiment["label"] == "positive":
            discount_rate = 0.1  # 10% discount for positive sentiment
        else:
            discount_rate = 0.05  # 5% discount otherwise
        
        new_price = max(self.current_price * (1 - discount_rate), self.min_price)
        
        if new_price < self.current_price:
            self.current_price = new_price
            return f"I appreciate your interest! I can offer you a special price of ${new_price:.2f}. What do you think?"
        else:
            return f"I'm already offering you a great price at ${self.current_price:.2f}. This is very competitive!"
