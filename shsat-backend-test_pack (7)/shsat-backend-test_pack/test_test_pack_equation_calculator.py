#!/usr/bin/env python3
"""
Test script for Test Pack Equation Calculator API
"""

import requests
import json

# Base URL for test pack equation calculator API
BASE_URL = "http://localhost:8000/api/test-pack"

def test_create_question():
    """Test creating a test pack equation calculator question"""
    url = f"{BASE_URL}/equation-calculator/create"
    
    data = {
        "question": "What is the value of x if 3x + 5 = 14?",
        "correct_answers": [
            {
                "answer": "x = 3",
                "is_primary": True,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "3",
                "is_primary": False,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "x = 3.0",
                "is_primary": False,
                "created_by": "teacher@example.com"
            }
        ],
        "test_id": 1,
        "question_number": 10,
        "page_number": 15,
        "question_image_url": "https://example.com/test-diagram.jpg",
        "is_active": True,
        "subject": "Mathematics",
        "difficulty": 3,
        "question_category_id": 1,
        "created_by": "teacher@example.com",
        "last_edited_by": "teacher@example.com"
    }
    
    response = requests.post(url, json=data)
    print(f"Create Question Response: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
        return response.json().get("question_id")  # Use question_id instead of id
    else:
        print(f"Error: {response.text}")
        return None

def test_get_question(question_id):
    """Test getting a test pack equation calculator question"""
    url = f"{BASE_URL}/equation-calculator/get/{question_id}"
    
    response = requests.get(url)
    print(f"Get Question Response: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.text}")

def test_update_question(question_id):
    """Test updating a test pack equation calculator question"""
    url = f"{BASE_URL}/equation-calculator/update/{question_id}"
    
    data = {
        "question": "What is the value of x if 3x + 5 = 14? (Updated)",
        "correct_answers": [
            {
                "answer": "x = 3",
                "is_primary": True,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "3",
                "is_primary": False,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "\\frac{9}{3}",
                "is_primary": False,
                "created_by": "teacher@example.com"
            }
        ],
        "question_image_url": "https://example.com/updated-test-diagram.jpg",
        "is_active": True,
        "subject": "Mathematics",
        "difficulty": 4,
        "question_category_id": 2,
        "last_edited_by": "teacher@example.com"
    }
    
    response = requests.put(url, json=data)
    print(f"Update Question Response: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.text}")

def test_search_questions():
    """Test searching test pack equation calculator questions"""
    url = f"{BASE_URL}/equation-calculator/search"
    params = {
        "q": "value",
        "limit": 5,
        "offset": 0
    }
    
    response = requests.get(url, params=params)
    print(f"Search Questions Response: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.text}")

def test_get_questions_by_test():
    """Test getting questions by test ID"""
    url = f"{BASE_URL}/equation-calculator/all"
    params = {
        "test_id": 1,
        "limit": 10,
        "offset": 0
    }
    
    response = requests.get(url, params=params)
    print(f"Get Questions by Test Response: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.text}")

def test_get_all_questions():
    """Test getting all questions"""
    url = f"{BASE_URL}/equation-calculator/all"
    params = {
        "limit": 10,
        "offset": 0
    }
    
    response = requests.get(url, params=params)
    print(f"Get All Questions Response: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.text}")

def test_delete_question(question_id):
    """Test deleting a test pack equation calculator question"""
    url = f"{BASE_URL}/equation-calculator/delete/{question_id}"
    
    response = requests.delete(url)
    print(f"Delete Question Response: {response.status_code}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.text}")

def test_advanced_examples():
    """Test advanced equation calculator examples"""
    
    # Test 1: Fraction Question
    fraction_data = {
        "question": "Simplify the fraction: 8/12",
        "correct_answers": [
            {
                "answer": "2/3",
                "is_primary": True,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "\\frac{2}{3}",
                "is_primary": False,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "0.666...",
                "is_primary": False,
                "created_by": "teacher@example.com"
            }
        ],
        "test_id": 2,
        "is_active": True,
        "subject": "Mathematics",
        "difficulty": 2,
        "question_category_id": 1,
        "created_by": "teacher@example.com",
        "last_edited_by": "teacher@example.com"
    }
    
    response = requests.post(f"{BASE_URL}/equation-calculator/create", json=fraction_data)
    print(f"Fraction Question Response: {response.status_code}")
    if response.status_code == 200:
        print("Fraction question created successfully")
        fraction_id = response.json().get("question_id")  # Use question_id
        # Clean up
        requests.delete(f"{BASE_URL}/equation-calculator/delete/{fraction_id}")
    else:
        print(f"Error creating fraction question: {response.text}")
    
    # Test 2: Quadratic Equation
    quadratic_data = {
        "question": "Solve the quadratic equation: x² - 5x + 6 = 0",
        "correct_answers": [
            {
                "answer": "x = 2, x = 3",
                "is_primary": True,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "x = 3, x = 2",
                "is_primary": False,
                "created_by": "teacher@example.com"
            },
            {
                "answer": "x = 2 or x = 3",
                "is_primary": False,
                "created_by": "teacher@example.com"
            }
        ],
        "test_id": 3,
        "is_active": True,
        "subject": "Mathematics",
        "difficulty": 4,
        "question_category_id": 2,
        "created_by": "teacher@example.com",
        "last_edited_by": "teacher@example.com"
    }
    
    response = requests.post(f"{BASE_URL}/equation-calculator/create", json=quadratic_data)
    print(f"Quadratic Question Response: {response.status_code}")
    if response.status_code == 200:
        print("Quadratic question created successfully")
        quadratic_id = response.json().get("question_id")  # Use question_id
        # Clean up
        requests.delete(f"{BASE_URL}/equation-calculator/delete/{quadratic_id}")
    else:
        print(f"Error creating quadratic question: {response.text}")

if __name__ == "__main__":
    print("🧪 Testing Test Pack Equation Calculator API")
    print("=" * 50)
    
    # Test 1: Create Question
    print("\n1. Creating a test pack equation calculator question...")
    question_id = test_create_question()
    
    if question_id:
        # Test 2: Get Question
        print("\n2. Getting the created question...")
        test_get_question(question_id)
        
        # Test 3: Update Question
        print("\n3. Updating the question...")
        test_update_question(question_id)
        
        # Test 4: Search Questions
        print("\n4. Searching questions...")
        test_search_questions()
        
        # Test 5: Get Questions by Test
        print("\n5. Getting questions by test...")
        test_get_questions_by_test()
        
        # Test 6: Get All Questions
        print("\n6. Getting all questions...")
        test_get_all_questions()
        
        # Test 7: Advanced Examples
        print("\n7. Testing advanced examples...")
        test_advanced_examples()
        
        # Test 8: Delete Question
        print("\n8. Deleting the question...")
        test_delete_question(question_id)
    
    print("\n✅ Test Pack Equation Calculator API testing completed!")