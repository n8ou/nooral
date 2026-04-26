import os
from flask import Flask, send_from_directory, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from google import genai
import json
from datetime import datetime
import uuid


# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder='public', static_url_path='')
CORS(app)

# Initialize Gemini Client
# The client automatically picks up GEMINI_API_KEY from the environment
try:
    client = genai.Client()
except Exception as e:
    print(f"Error initializing Gemini client: {e}")
    client = None

@app.route('/')
def serve_index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    if not client:
        return jsonify({"error": "Gemini API client not initialized. Check your API key."}), 500

    data = request.json
    user_message = data.get('message', '')

    if not user_message:
        return jsonify({"error": "No message provided"}), 400

    system_prompt = """أنت مساعد ذكي ولطيف جداً لـ "عيادة نور الخير لطب الأسنان" والتجميل بإشراف الدكتور نور.
موقع العيادة: العراق، بغداد، البلديات، شارع الحشد.
رقم الواتساب للحجز والأسئلة: 07780034783.
ساعات العمل: يومياً من 4 مساءً حتى 10 مساءً.
الخدمات المتوفرة: استشارة عامة، حشوات وعلاج عصب، زراعة أسنان تركي وسويسري، تجميل (ابتسامة هوليود)، تقويم أسنان، وتبييض.
أجب باختصار وبطريقة ودية عن سؤال المريض، وإذا سأل عن الحجز وجهه لاستخدام نموذج الحجز أسفل الموقع أو زر الواتساب."""

    try:
        # Generate response using the new google-genai SDK
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=f"{system_prompt}\n\nسؤال المريض: {user_message}",
        )
        
        return jsonify({"reply": response.text})

    except Exception as e:
        print(f"Error making API call: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory(app.static_folder, path)


@app.route('/api/book', methods=['POST'])
def book():
    data = request.json
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    # Add a timestamp to the booking
    data['timestamp'] = datetime.now().isoformat()
    data['id'] = str(uuid.uuid4())
    
    # Save the booking to 'bookings.json' in the current directory
    filename = 'bookings.json'
    bookings = []
    
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                bookings = json.load(f)
        except json.JSONDecodeError:
            pass # File might be empty
            
    bookings.append(data)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(bookings, f, ensure_ascii=False, indent=4)
        
    return jsonify({"success": True, "message": "Booking received."})

@app.route('/api/bookings', methods=['GET'])
def get_bookings():
    password = request.args.get('password')
    # كلمة مرور بسيطة للدكتور للوصول إلى الحجوزات
    if password != 'noor2024':
        return jsonify({"error": "غير مصرح لك بالوصول"}), 401

    filename = 'bookings.json'
    if not os.path.exists(filename):
        return jsonify([])
        
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            bookings = json.load(f)
            # Reverse the list so newest bookings appear first
            return jsonify(bookings[::-1])
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/bookings/<booking_id>', methods=['DELETE'])
def delete_booking(booking_id):
    password = request.headers.get('Authorization') or request.args.get('password')
    if password != 'noor2024':
        return jsonify({"error": "غير مصرح لك بالوصول"}), 401

    filename = 'bookings.json'
    if not os.path.exists(filename):
        return jsonify({"error": "No bookings found"}), 404
        
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            bookings = json.load(f)
            
        initial_len = len(bookings)
        bookings = [b for b in bookings if b.get('id') != booking_id and b.get('timestamp') != booking_id]

        if len(bookings) == initial_len:
             return jsonify({"error": "Booking not found"}), 404
             
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(bookings, f, ensure_ascii=False, indent=4)
            
        return jsonify({"success": True, "message": "Booking deleted."})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
