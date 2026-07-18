# Car Notification Chatbot - Phase 1

A WhatsApp notification bot that alerts customers about their scheduled car appointments.

## Features
- 🔄 Real-time MongoDB change stream monitoring
- 📱 WhatsApp messaging via Twilio
- 📝 Comprehensive logging
- 🧪 Test endpoint for manual notifications
- ❤️ Health check endpoint

## Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```

Edit `.env` with your actual values:
- **Twilio**: Get from [Twilio Console](https://console.twilio.com/)
- **MongoDB**: Your MongoDB connection URI
- **Flask Port**: Default is 5000

### 3. Twilio WhatsApp Setup
1. Go to Twilio Console > Messaging > Try it out > Send a WhatsApp message
2. Follow instructions to enable WhatsApp sandbox
3. Note your WhatsApp sandbox number (e.g., `whatsapp:+14155238886`)

### 4. Run the Bot
```bash
python chatbot.py
```

### 5. Expose with ngrok
In a separate terminal:
```bash
ngrok http 5000
```

Copy the ngrok URL (e.g., `https://abc123.ngrok.io`)

### 6. Configure Twilio Webhook
1. Go to Twilio Console > Messaging > Settings > WhatsApp sandbox settings
2. Set "When a message comes in" to: `https://your-ngrok-url.ngrok.io/webhook`
3. Save

## How It Works

1. **MongoDB Monitoring**: The bot watches for new documents inserted into your MongoDB collection
2. **Message Formatting**: Extracts car details and formats an engaging message
3. **WhatsApp Delivery**: Sends the message with car image to the customer's WhatsApp

## Endpoints

### `GET /health`
Health check endpoint
```bash
curl http://localhost:5000/health
```

### `POST /webhook`
Twilio webhook endpoint (configured in Twilio Console)

### `POST /test-notification`
Test endpoint to manually send a notification
```bash
curl -X POST http://localhost:5000/test-notification \
  -H "Content-Type: application/json" \
  -d '{
    "phone": "+1234567890",
    "record": {
      "title": "2020 Honda Civic",
      "make": "Honda",
      "model_name": "Civic",
      "model_year": 2020,
      "price": "$15,000",
      "vin": "1HGBH41JXMN109186",
      "State": "California",
      "image_url": "https://example.com/car.jpg",
      "time_of_meeting": "Tomorrow at 3 PM"
    }
  }'
```

## MongoDB Record Structure

The bot expects records with this structure:
```json
{
  "title": "2020 Honda Civic",
  "price": "$15,000",
  "description": "Great condition",
  "vin": "1HGBH41JXMN109186",
  "make": "Honda",
  "model_name": "Civic",
  "model_year": 2020,
  "State": "California",
  "image_url": "https://example.com/car.jpg",
  "contact_info": {
    "phone": "+1234567890"
  },
  "time_of_meeting": "Tomorrow at 3 PM"
}
```

## Logging

Logs are written to:
- Console (stdout)
- `chatbot.log` file

Log format: `timestamp - logger - level - message`

## Troubleshooting

**Bot not sending messages?**
- Check Twilio credentials in `.env`
- Verify phone number format: `+1234567890`
- Check logs for errors

**MongoDB connection issues?**
- Verify MongoDB URI in `.env`
- Ensure MongoDB is running
- Check collection name

**ngrok issues?**
- Restart ngrok if URL changes
- Update Twilio webhook URL

## Phase 1 Scope

This is Phase 1 - a simple notification system. Features:
- ✅ Monitor MongoDB for new appointments
- ✅ Send WhatsApp notifications
- ✅ Include car details and images
- ❌ No conversation handling (Phase 2+)
- ❌ No context tracking (Phase 2+)

## License

MIT
