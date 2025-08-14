#!/usr/bin/env python3
"""
Simple test script for Equation Calculator API
"""

import requests
import json

# Base URL
BASE_URL = "http://localhost:8000/api/pre-shsat"

def test_equation_calculator_api():
    """Test the equation calculator API endpoints"""
    
    print("🧪 Testing Equation Calculator API")
    print("=" * 50)
    
    # Test data
    test_question = {
        "question": "Solve for x: 2x + 3 = 7",
        "correct_answers": [
            {
                "answer": "x = 2",
                "is_primary": True,
                "created_by": "test_teacher@example.com"
            },
            {
                "answer": "2",
                "is_primary": False,
                "created_by": "test_teacher@example.com"
            }
        ],
        "explanation": "Subtract 3 from both sides: 2x = 4, then divide by 2: x = 2",
        "chapter_number": 1,
        "topic_id": 1,
        "created_by": "test_teacher@example.com",
        "last_edited_by": "test_teacher@example.com"
    }
    
    # Test 1: Create question
    print("\n1. Creating equation calculator question...")
    try:
        response = requests.post(f"{BASE_URL}/questions/equation-calculator", json=test_question)
        if response.status_code == 200:
            created_question = response.json()
            question_id = created_question["id"]
            print(f"✅ Question created successfully with ID: {question_id}")
            print(f"   Question: {created_question['question']}")
            print(f"   Number of answers: {len(created_question['correct_answers'])}")
        else:
            print(f"❌ Failed to create question: {response.status_code}")
            print(f"   Response: {response.text}")
            return
    except Exception as e:
        print(f"❌ Error creating question: {str(e)}")
        return
    
    # Test 2: Get question
    print(f"\n2. Retrieving question {question_id}...")
    try:
        response = requests.get(f"{BASE_URL}/questions/equation-calculator/{question_id}")
        if response.status_code == 200:
            retrieved_question = response.json()
            print(f"✅ Question retrieved successfully")
            print(f"   Question: {retrieved_question['question']}")
            print(f"   Number of answers: {len(retrieved_question['correct_answers'])}")
        else:
            print(f"❌ Failed to retrieve question: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        print(f"❌ Error retrieving question: {str(e)}")
    
    # Test 3: Search questions
    print(f"\n3. Searching for questions containing 'solve'...")
    try:
        response = requests.get(f"{BASE_URL}/questions/equation-calculator/search?q=solve&limit=5")
        if response.status_code == 200:
            search_results = response.json()
            print(f"✅ Found {len(search_results)} questions containing 'solve'")
        else:
            print(f"❌ Failed to search questions: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        print(f"❌ Error searching questions: {str(e)}")
    
    # Test 4: Delete question
    print(f"\n4. Deleting question {question_id}...")
    try:
        response = requests.delete(f"{BASE_URL}/questions/equation-calculator/{question_id}")
        if response.status_code == 200:
            print(f"✅ Question deleted successfully")
        else:
            print(f"❌ Failed to delete question: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        print(f"❌ Error deleting question: {str(e)}")
    
    print("\n" + "=" * 50)
    print("🏁 API testing completed!")

if __name__ == "__main__":
    test_equation_calculator_api()