import eel
import random
import json
import os
import sys
from typing import Dict, List

# Try to import g4f with fallback
USE_G4F = False
try:
    import g4f
    from g4f.client import Client
    from g4f.Provider import OpenaiChat
    
    # Initialize g4f client
    client = Client(provider=OpenaiChat)
    USE_G4F = True
except ImportError:
    print("g4f not found. Using fallback questions.")
except Exception as e:
    print(f"Warning: Could not initialize g4f client. Using fallback questions. Error: {e}")

# Initialize eel with absolute path to web directory
script_dir = os.path.dirname(os.path.abspath(__file__))
web_dir = os.path.join(script_dir, 'web')
eel.init(web_dir)

# Game state
players = []
current_player_index = 0
game_started = False

# Fallback questions in case g4f fails
FALLBACK_QUESTIONS = {
    "6": [
        {
            "question": "What is 12 x 5?",
            "options": ["50", "60", "70", "80"],
            "answer_index": 1
        },
        {
            "question": "What is the capital of France?",
            "options": ["London", "Berlin", "Paris", "Madrid"],
            "answer_index": 2
        }
    ],
    "7": [
        {
            "question": "What is the square root of 144?",
            "options": ["10", "11", "12", "13"],
            "answer_index": 2
        },
        {
            "question": "Which planet is known as the Red Planet?",
            "options": ["Venus", "Mars", "Jupiter", "Saturn"],
            "answer_index": 1
        }
    ],
    "8": [
        {
            "question": "What is the chemical symbol for Gold?",
            "options": ["Go", "Gl", "Au", "Ag"],
            "answer_index": 2
        },
        {
            "question": "What is the largest mammal in the world?",
            "options": ["Elephant", "Blue Whale", "Giraffe", "Polar Bear"],
            "answer_index": 1
        }
    ],
    "9": [
        {
            "question": "What is the value of π (pi) to two decimal places?",
            "options": ["3.14", "3.16", "3.18", "3.20"],
            "answer_index": 0
        },
        {
            "question": "Which gas do plants absorb from the atmosphere?",
            "options": ["Oxygen", "Nitrogen", "Carbon Dioxide", "Hydrogen"],
            "answer_index": 2
        }
    ],
    "10": [
        {
            "question": "What is the formula for the area of a circle?",
            "options": ["2πr", "πr²", "2πr²", "πd"],
            "answer_index": 1
        },
        {
            "question": "Which element has the chemical symbol 'O'?",
            "options": ["Gold", "Osmium", "Oxygen", "Oganesson"],
            "answer_index": 2
        }
    ]
}

def generate_question(player_class: int, target_square: int) -> dict:
    """Generate a question using g4f or fallback to predefined questions"""
    if USE_G4F:
        try:
            # First try the client-based approach
            try:
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{
                        "role": "user",
                        "content": f"Generate a multiple choice question for a {player_class}th grade student. The question should be related to the number {target_square}. Return in JSON format with 'question', 'options' (list of 4), and 'answer_index' (0-3)."
                    }]
                )
                content = response.choices[0].message.content
            except Exception as e:
                print(f"Error with g4f client: {e}")
                # Fall back to direct API if client fails
                response = g4f.ChatCompletion.create(
                    model=g4f.models.gpt_35_turbo,
                    messages=[{
                        "role": "user",
                        "content": f"Generate a multiple choice question for a {player_class}th grade student. The question should be related to the number {target_square}. Return in JSON format with 'question', 'options' (list of 4), and 'answer_index' (0-3)."
                    }]
                )
                content = response
            
            # Clean and parse the response
            content = str(content).strip()
            if content.startswith('```json'):
                content = content[7:]
            if content.endswith('```'):
                content = content[:-3]
            
            try:
                question_data = json.loads(content)
                # Validate the response has required fields
                if all(key in question_data for key in ['question', 'options', 'answer_index']):
                    if isinstance(question_data['options'], list) and len(question_data['options']) == 4:
                        if 0 <= question_data['answer_index'] <= 3:
                            return question_data
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON from g4f: {e}")
                print(f"Response content: {content}")
            
            print("Falling back to predefined questions due to invalid response format")
            
        except Exception as e:
            print(f"Error generating question with g4f: {e}")
    
    # Fallback to predefined questions if g4f fails or is not available
    class_questions = FALLBACK_QUESTIONS.get(str(player_class), FALLBACK_QUESTIONS["6"])
    return random.choice(class_questions)

@eel.expose
def start_game(player_data: List[Dict]) -> bool:
    """Initialize the game with player data"""
    global players, current_player_index, game_started
    players = [{"name": p["name"], "class": p["class"], "position": 0} for p in player_data]
    current_player_index = 0
    game_started = True
    return True

@eel.expose
def get_question(player_class: int, target_square: int) -> Dict:
    """Get a question for the player"""
    return generate_question(player_class, target_square)

@eel.expose
def record_answer(player_index: int, correct: bool, new_position: int) -> Dict:
    """Record the answer and return updated game state"""
    global current_player_index
    
    if correct:
        players[player_index]["position"] = new_position
    else:
        players[player_index]["position"] = 0  # Reset to start if wrong answer
    
    # Move to next player
    current_player_index = (current_player_index + 1) % len(players)
    
    return {
        "players": players,
        "current_player": current_player_index,
        "game_over": any(p["position"] >= 100 for p in players)
    }

@eel.expose
def get_game_state() -> Dict:
    """Get current game state"""
    return {
        "players": players,
        "current_player": current_player_index,
        "game_started": game_started
    }

if __name__ == '__main__':
    eel.start('index.html', size=(1000, 800), port=8080, mode='chrome')
