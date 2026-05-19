import google.generativeai as genai
import os

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.0-flash")


def generate_pitch(startup):

    prompt = f"""
    Create a powerful startup investor pitch.

    Startup Name: {startup['startup_name']}
    Tagline: {startup['tagline']}
    Problem: {startup['problem']}
    Solution: {startup['solution']}
    Innovation: {startup['innovation']}

    Generate:
    - Short investor pitch
    - Future vision
    - Funding appeal
    """

    try:
        response = model.generate_content(prompt)

        return response.text

    except Exception as e:
        print("Gemini Error:", e)

        return f"""
🚀 {startup['startup_name']}

Problem:
{startup['problem']}

Solution:
{startup['solution']}

Innovation:
{startup['innovation']}

Investor Pitch:
AI-powered startup solving real-world problems with scalable technology.

Future Vision:
Building the future of intelligent automation.
"""