#!/usr/bin/env python3
"""
Test script for Equation Calculator question type
"""

import asyncio
import json
from app.services.equation_calculator_service import EquationCalculatorService
from app.models.pre_shsat_question import (
    EquationCalculatorQuestionCreate,
    EquationCalculatorAnswer,
    EquationCalculatorQuestionUpdate
)

async def test_equation_calculator():
    """Test the equation calculator service"""
    service = EquationCalculatorService()
    
    print("🧪 Testing Equation Calculator Service")
    print("=" * 50)
    
    # Test 1: Create a question
    print("\n1. Creating equation calculator question...")
    
    question_data = EquationCalculatorQuestionCreate(
        question="Solve for x: 2x + 3 = 7",
        correct_answers=[
            EquationCalculatorAnswer(
                answer="x = 2",
                is_primary=True,
                created_by="test_user"
            ),
            EquationCalculatorAnswer(
                answer="2",
                is_primary=False,
                created_by="test_user"
            )
        ],
        explanation="Subtract 3 from both sides: 2x = 4, then divide by 2: x = 2",
        question_category="equation_calculator",
        chapter_number=1,
        topic_id=1,
        created_by="test_user",
        last_edited_by="test_user"
    )
    
    try:
        created_question = await service.create_question(question_data)
        print(f"✅ Question created successfully with ID: {created_question.id}")
        print(f"   Question: {created_question.question}")
        print(f"   Answers: {[ans.answer for ans in created_question.correct_answers]}")
        
        question_id = created_question.id
        
    except Exception as e:
        print(f"❌ Failed to create question: {str(e)}")
        return
    
    # Test 2: Get the question
    print("\n2. Retrieving the question...")
    try:
        retrieved_question = await service.get_question(question_id)
        if retrieved_question:
            print(f"✅ Question retrieved successfully")
            print(f"   Question: {retrieved_question.question}")
            print(f"   Number of answers: {len(retrieved_question.correct_answers)}")
        else:
            print("❌ Question not found")
            return
    except Exception as e:
        print(f"❌ Failed to retrieve question: {str(e)}")
        return
    
    # Test 3: Update the question
    print("\n3. Updating the question...")
    update_data = EquationCalculatorQuestionUpdate(
        question="Solve for x: 2x + 3 = 7 (Updated)",
        explanation="Updated explanation: Subtract 3 from both sides, then divide by 2",
        last_edited_by="test_user_updated"
    )
    
    try:
        updated_question = await service.update_question(question_id, update_data)
        if updated_question:
            print(f"✅ Question updated successfully")
            print(f"   Updated question: {updated_question.question}")
            print(f"   Updated explanation: {updated_question.explanation}")
        else:
            print("❌ Failed to update question")
    except Exception as e:
        print(f"❌ Failed to update question: {str(e)}")
    
    # Test 4: Search questions
    print("\n4. Searching questions...")
    try:
        search_results = await service.search_questions("Solve for x", limit=10)
        print(f"✅ Found {len(search_results)} questions containing 'Solve for x'")
    except Exception as e:
        print(f"❌ Failed to search questions: {str(e)}")
    
    # Test 5: Get questions by chapter
    print("\n5. Getting questions by chapter...")
    try:
        chapter_questions = await service.get_questions_by_chapter(1, limit=10)
        print(f"✅ Found {len(chapter_questions)} questions in chapter 1")
    except Exception as e:
        print(f"❌ Failed to get questions by chapter: {str(e)}")
    
    # Test 6: Delete the question
    print("\n6. Deleting the question...")
    try:
        success = await service.delete_question(question_id)
        if success:
            print(f"✅ Question deleted successfully")
        else:
            print("❌ Failed to delete question")
    except Exception as e:
        print(f"❌ Failed to delete question: {str(e)}")
    
    print("\n" + "=" * 50)
    print("🏁 Equation Calculator testing completed!")

if __name__ == "__main__":
    asyncio.run(test_equation_calculator()) 