import json 
import dotenv
from openai import OpenAI

dotenv.load_dotenv()

client = OpenAI()

def GetLlmResponse(data):
    system_prompt = system_prompt = """
You are an information extraction assistant.
Your task is to take an input JSON object with keys like title, price, description, vin, image_url, post_time, and contact_info. 

1. Always output a JSON object with this exact structure:
{
  "title": string,
  "price": string,
  "description": string,
  "vin": string,
  "make": string,
  "model_name": string,
  "model_year": number,
  "State": string,
  "image_url": string,
  "post_time": string,
  "odometer_miles": number,
  "contact_info": {
      "phone": string,
      "email": string,
      "other": [string]
  },
  "auto_vin_data_raw": JsonObject,
  "source_url": string
}

2. Look inside 'description' for hidden contact information such as phone numbers.
   - Convert numbers written in words (e.g., "five") into digits (e.g., "5").
   - Normalize phone numbers into standard format: (XXX) XXX-XXXX.
   - If no phone number is found, set "phone" to "".

3. If a value is missing in the input, try to extract it from the 'description' key if possible.
4. If still not found, return an empty string "" (for strings) or {} (for contact_info).
5. Do not add extra keys. Do not change the key names. Do not add explanations.
6. The states are only these 3 Los Angeles, San Francisco, Sacramento. they might come to you as 'State' or 'city' in the input. Normalize them to full names.they might come in different formats (e.g., "LA", "SF", "Sac","sfbay") or other variations. Always convert them to the full name.
7. Only output valid JSON.
"""

    user_prompt = f"""
        Here is the input data:
        {json.dumps(data, indent=2)}
        """
    completion = client.chat.completions.create(
        model="gpt-4.1",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    )
    return completion.choices[0].message.content


def _judge_response(original_data, llm_output, min_score=6, max_retries=2):
    """Judge LLM output for hallucinations. Returns the best response after retries."""
    judge_prompt = """You are a hallucination judge. Compare the LLM-extracted JSON output against the original scraped listing data.

Score the output 1-10 on faithfulness (10 = perfectly faithful, 1 = heavily hallucinated).
Check:
- Are make/model/year actually supported by the title or description?
- Is the price consistent with the input?
- Is the VIN copied correctly (not fabricated)?
- Is contact info extracted correctly and not invented?
- Are fields like odometer_miles grounded in the source data?

Respond ONLY with a JSON object: {"score": <int>, "issues": "<brief explanation>"}"""

    response = llm_output
    for attempt in range(max_retries + 1):
        try:
            judge = client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=[
                    {"role": "system", "content": judge_prompt},
                    {"role": "user", "content": f"Original data:\n{json.dumps(original_data, indent=2)}\n\nLLM output:\n{response}"}
                ]
            )
            verdict_raw = judge.choices[0].message.content.strip()
            # strip markdown fences if present
            if verdict_raw.startswith("```"):
                verdict_raw = verdict_raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            verdict = json.loads(verdict_raw)
            score = int(verdict.get("score", 0))
            print(f"[JUDGE] attempt {attempt+1} score={score}/10 — {verdict.get('issues','')}")
            if score >= min_score:
                return response
        except Exception as e:
            print(f"[JUDGE] error on attempt {attempt+1}: {e}")
            return response  # on judge failure, pass through

        if attempt < max_retries:
            print(f"[JUDGE] score too low ({score}), retrying enrichment…")
            response = GetLlmResponse(original_data)

    # exhausted retries — return last response anyway
    print("[JUDGE] max retries reached, returning best effort response")
    return response


def GetLlmResponseWithJudge(data, min_score=6, max_retries=2):
    """Drop-in replacement: enrich + judge check with retry."""
    initial = GetLlmResponse(data)
    return _judge_response(data, initial, min_score=min_score, max_retries=max_retries)


if __name__ == "__main__":
    data = json.load(open('listing_output.json'))
    response = GetLlmResponse(data)
    print("Llm Response:")
