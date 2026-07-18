import json
import dotenv
from openai import OpenAI
from datetime import datetime

dotenv.load_dotenv()
client = OpenAI()


def _validate_and_normalize(parsed):
    """Ensure parsed dict contains only the allowed keys and types.
    Allowed keys returned to caller:
      - label: one of the user-defined labels (string)
      - is_contacted: bool
      - reschedule_time: string (ISO datetime) or None
      - reschedule_in_hours: number or None (derived from reschedule_time when possible)
      - meeting_details: dict (may contain time/date/location) or {}
      - confidence: float between 0 and 1
      - notes: string
    """
    allowed_labels = {
        'Success',
        'Did Not Pick',
        'Unsuccessful - Busy with Specified Reschedule Time',
        'Unsuccessful - Busy without Specified Reschedule Time',
        'Unsuccessful - Other'
    }

    out = {
        'label': 'Did Not Pick',
        'is_contacted': False,
        'reschedule_time': None,
        'reschedule_in_hours': None,
        'meeting_details': {},
        'confidence': 0.0,
        'notes': ''
    }

    if not isinstance(parsed, dict):
        out['notes'] = str(parsed)
        return out

    # Label
    label = parsed.get('label') or parsed.get('outcome') or parsed.get('result')
    if isinstance(label, str) and label in allowed_labels:
        out['label'] = label

    # is_contacted
    is_contacted = parsed.get('is_contacted')
    if isinstance(is_contacted, bool):
        out['is_contacted'] = is_contacted

    # Prefer reschedule_time (HH:MM or ISO); fallback to reschedule_in_hours if provided
    resch_time = parsed.get('reschedule_time') if 'reschedule_time' in parsed else parsed.get('reschedule')

    import datetime

    def _parse_time_to_hours(a):
        """Return (iso_dt_string or None, hours_from_now or None). Accepts ISO or common human times."""
        if not a:
            return None, None
        if isinstance(a, (int, float)):
            return None, float(a)
        if not isinstance(a, str):
            return None, None
        s = a.strip()

        # Try ISO datetime
        try:
            dt = datetime.datetime.fromisoformat(s)
            now = datetime.datetime.now(dt.tzinfo) if dt.tzinfo else datetime.datetime.now()
            delta = dt - now
            hours = delta.total_seconds() / 3600.0
            return dt.isoformat(), hours
        except Exception:
            pass

        # Try HH:MM or h:mm AM/PM formats (assume local date)
        try:
            s2 = s.upper().replace('.', '')
            today = datetime.date.today()
            for fmt in ("%H:%M", "%I:%M %p", "%I %p", "%H:%M:%S"):
                try:
                    tt = datetime.datetime.strptime(s2, fmt).time()
                    dt = datetime.datetime.combine(today, tt)
                    now = datetime.datetime.now()
                    if dt < now:
                        dt = dt + datetime.timedelta(days=1)
                    delta = dt - now
                    hours = delta.total_seconds() / 3600.0
                    return dt.isoformat(), hours
                except Exception:
                    continue
        except Exception:
            pass

        # Try numeric hours string
        try:
            num = float(s)
            return None, num
        except Exception:
            return None, None

    rt_iso, hrs = _parse_time_to_hours(resch_time)
    if rt_iso:
        out['reschedule_time'] = rt_iso
        out['reschedule_in_hours'] = float(hrs) if hrs is not None else None
    else:
        # fallback to explicit reschedule_in_hours field if provided
        resch = parsed.get('reschedule_in_hours') if 'reschedule_in_hours' in parsed else parsed.get('reschedule')
        if isinstance(resch, (int, float)):
            out['reschedule_in_hours'] = float(resch)
        else:
            try:
                if isinstance(resch, str) and resch.strip() != '':
                    out['reschedule_in_hours'] = float(resch.strip())
            except Exception:
                out['reschedule_in_hours'] = None

    # meeting_details
    md = parsed.get('meeting_details', {})
    if isinstance(md, dict):
        out['meeting_details'] = md

    # confidence
    conf = parsed.get('confidence')
    try:
        conff = float(conf)
        if conff < 0:
            conff = 0.0
        if conff > 1:
            conff = 1.0
        out['confidence'] = conff
    except Exception:
        out['confidence'] = 0.0

    # notes
    notes = parsed.get('notes')
    if isinstance(notes, str):
        out['notes'] = notes
    else:
        out['notes'] = ''

    return out


def ClassifyCallOutcome(record, reschedule_default_hours: int = 1):
    """Classify a call record according to the user's labels.

    Parameters:
      - record: dict with call data (transcript, summaries, metadata)
      - reschedule_default_hours: integer default hours to suggest when rescheduling is implied

    Returns a dict with keys:
      - label (string): one of the defined labels
      - is_contacted (bool)
      - reschedule_time (ISO string or null)
      - reschedule_in_hours (float|null)
      - meeting_details (dict)
      - confidence (float 0-1)
      - notes (string)
    """

    system_prompt = f'''
You are an assistant that classifies call outcomes. Use the following defined labels exactly when appropriate:

Important Note:
- Current time is : {datetime.now()}

1) Success
   - Definition: The person picked up the call, engaged with the agent, and a meeting was successfully scheduled.
   - System action: is_contacted = True, meeting_details should contain any time/date/location mentioned.

2) Did Not Pick
   - Definition: The person did not answer the call and no meeting was scheduled.
   - System action: is_contacted = False. Suggest a rescheduled_time {reschedule_default_hours} ahead of the current time.

3) Unsuccessful - Busy with Specified Reschedule Time
   - Definition: The call was answered, the person was busy but suggested another time for a call/meeting.
   - System action: is_contacted = False. If a specific time was suggested, set reschedule_time (HH:MM or ISO). You may also include reschedule_in_hours as a numeric fallback.

4) Unsuccessful - Busy without Specified Reschedule Time
   - Definition: The call was answered, the person was busy and did not provide an alternative time.
   - System action: is_contacted = False, reschedule_in_hours may be null or defaulted by the system to {reschedule_default_hours} hours.

5) Unsuccessful - Other
   - Use when call was answered but outcome doesn't match the above.

Return strictly a JSON object with exactly these keys (no extra keys):
  - label: string (one of the exact labels above)
  - is_contacted: boolean
  - reschedule_time: string (HH:MM 24-hour or ISO datetime) or null
  - reschedule_in_hours: number or null (optional; if omitted, the system will compute it from reschedule_time when possible)
  - meeting_details: object (may be empty) with keys like time, date, location
  - confidence: number between 0 and 1
  - notes: string (optional clarifying text)

Do not add any additional keys or explanatory prose. If unsure, choose an appropriate label and set confidence accordingly.
'''

    user_prompt = f"Here is the call record:\n{json.dumps(record, indent=2)}"

    try:
        resp = client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=400
        )
        content = resp.choices[0].message.content
        parsed = json.loads(content)
    except Exception as e:
        # fallback: return a conservative Did Not Pick
        return {
            'label': 'Did Not Pick',
            'is_contacted': False,
            'reschedule_time': None,
            'reschedule_in_hours': float(reschedule_default_hours) if reschedule_default_hours else None,
            'meeting_details': {},
            'confidence': 0.0,
            'notes': f'LLM error or invalid JSON response: {str(e)}'
        }

    return _validate_and_normalize(parsed)


if __name__ == "__main__":
    data = {
        "user_id": "12345",
        "meeting_time": "3:00 PM",
        "meeting_date": "2025-09-16",
        "meeting_location": "Fox University",
        "transcript_summary": "The agent asked about the car’s papers, tires, and recent work. The seller confirmed everything is in order. A meeting was scheduled for tomorrow at 3:00 PM at Fox University.",
        "call_summary_title": "Meeting scheduled to view 2016 Honda Civic at Fox University",
        "transcription": """[
    {
      "role": "agent",
      "message": "Hey!"
    },
    {
      "role": "user",
      "message": "Hello."
    },
    {
      "role": "agent",
      "message": "I'm calling about the 2010 Honda Civic LX you have for sale. I'm quite interested in it. Do you still have the papers for the car?\n"
    },
    {
      "role": "user",
      "message": "Can you call me later? I'm quite busy right now."
    },
    {
      "role": "agent",
      "message": "Okay, no problem. When would be a good time to call you back?\n"
    },
    {
      "role": "user",
      "message": "Can you call me at around like 4 p.m.?"
    },
    {
      "role": "agent",
      "message": "Got it. So I'll call you back around four p.m. to talk about the Honda Civic. Does that sound right?\n"
    },
    {
      "role": "user",
      "message": "Yeah"
    },
    {
      "role": "agent",
      "message": "Perfect. I'll talk to you then. Have a good one!\n"
    },
    {
      "role": "user",
      "message": "Goodbye"
    },
    {
      "role": "agent",
      "message": "Thank you for your time. Goodbye."
    }
  ]""",
        "audio": "https://example.com/audio/12345-call.mp3"
    }
    result = ClassifyCallOutcome(data, reschedule_default_hours=2)
    print(json.dumps(result, indent=2))
