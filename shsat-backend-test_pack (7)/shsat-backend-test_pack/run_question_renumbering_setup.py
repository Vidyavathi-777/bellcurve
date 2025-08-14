#!/usr/bin/env python3
"""
Script to set up and test the automatic question renumbering functionality.
This script will:
1. Run the migration to create the trigger
2. Clean up existing sequences
3. Test the trigger functionality
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the app directory to the Python path
sys.path.append(str(Path(__file__).parent / "app"))

from app.db.supabase import supabase
from app.services.question_renumbering_service import QuestionRenumberingService

async def run_migration():
    """Run the migration to create the trigger and functions."""
    print("🔄 Running migration to create question renumbering trigger...")
    
    try:
        # Read the migration file
        migration_path = Path(__file__).parent / "app" / "db" / "migrations" / "add_question_renumbering_trigger.sql"
        
        if not migration_path.exists():
            print(f"❌ Migration file not found at {migration_path}")
            return False
        
        with open(migration_path, 'r') as f:
            migration_sql = f.read()
        
        # Execute the migration
        result = supabase.rpc('exec_sql', {'sql': migration_sql}).execute()
        
        print("✅ Migration completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        return False

async def cleanup_existing_sequences():
    """Clean up existing gaps in question sequences."""
    print("🧹 Cleaning up existing question sequences...")
    
    try:
        results = QuestionRenumberingService.cleanup_existing_sequences()
        
        total_renumbered = sum(result.get('questions_renumbered', 0) for result in results)
        
        print(f"✅ Cleanup completed!")
        print(f"   - Tests processed: {len(results)}")
        print(f"   - Questions renumbered: {total_renumbered}")
        
        if results:
            print("   - Details:")
            for result in results:
                print(f"     Test {result['test_id']}: {result['questions_renumbered']} questions renumbered")
        
        return True
        
    except Exception as e:
        print(f"❌ Cleanup failed: {e}")
        return False

async def check_system_status():
    """Check the overall status of the renumbering system."""
    print("🔍 Checking system status...")
    
    try:
        # Get all sequences
        sequences = QuestionRenumberingService.get_all_test_sequences()
        
        print(f"📊 System Status:")
        print(f"   - Total tests: {len(sequences)}")
        
        if not sequences:
            print("   - No tests found in the database")
            return True
        
        # Check for gaps in each test
        tests_with_gaps = []
        total_gaps = 0
        
        for seq in sequences:
            test_id = seq["test_id"]
            verification = QuestionRenumberingService.verify_sequence_integrity(test_id)
            if not verification["is_valid"]:
                tests_with_gaps.append({
                    "test_id": test_id,
                    "gaps": verification["gaps"],
                    "total_questions": verification["total_questions"]
                })
                total_gaps += len(verification["gaps"])
        
        print(f"   - Tests with gaps: {len(tests_with_gaps)}")
        print(f"   - Total gaps: {total_gaps}")
        print(f"   - System healthy: {'✅ Yes' if len(tests_with_gaps) == 0 else '❌ No'}")
        
        if tests_with_gaps:
            print("   - Tests with gaps:")
            for test in tests_with_gaps:
                print(f"     Test {test['test_id']}: {len(test['gaps'])} gaps, {test['total_questions']} questions")
        
        return len(tests_with_gaps) == 0
        
    except Exception as e:
        print(f"❌ Status check failed: {e}")
        return False

async def test_trigger_functionality():
    """Test the trigger functionality with a sample deletion."""
    print("🧪 Testing trigger functionality...")
    
    try:
        # Get all test sequences
        sequences = QuestionRenumberingService.get_all_test_sequences()
        
        if not sequences:
            print("   - No tests available for testing")
            return True
        
        # Find a test with multiple questions
        test_to_use = None
        for seq in sequences:
            if seq["question_count"] >= 3:  # Need at least 3 questions to test properly
                test_to_use = seq
                break
        
        if not test_to_use:
            print("   - No tests with enough questions for testing")
            return True
        
        test_id = test_to_use["test_id"]
        questions = test_to_use["questions"]
        
        # Use the middle question for testing
        test_question = questions[len(questions) // 2]
        question_id = test_question["question_id"]
        
        print(f"   - Testing with Test {test_id}, Question {question_id}")
        
        # Test the trigger
        result = QuestionRenumberingService.test_trigger_with_sample_deletion(test_id, question_id)
        
        print(f"   - Test results:")
        print(f"     Before deletion: {result['before_count']} questions")
        print(f"     After deletion: {result['after_count']} questions")
        print(f"     Final count: {result['final_count']} questions")
        print(f"     Trigger worked: {'✅ Yes' if result['trigger_worked'] else '❌ No'}")
        
        return result['trigger_worked']
        
    except Exception as e:
        print(f"❌ Trigger test failed: {e}")
        return False

async def main():
    """Main function to run the setup process."""
    print("🚀 Starting Question Renumbering Setup")
    print("=" * 50)
    
    # Step 1: Run migration
    if not await run_migration():
        print("❌ Setup failed at migration step")
        return
    
    print()
    
    # Step 2: Cleanup existing sequences
    if not await cleanup_existing_sequences():
        print("❌ Setup failed at cleanup step")
        return
    
    print()
    
    # Step 3: Check system status
    if not await check_system_status():
        print("❌ Setup failed at status check")
        return
    
    print()
    
    # Step 4: Test trigger functionality
    if not await test_trigger_functionality():
        print("❌ Setup failed at trigger test")
        return
    
    print()
    print("🎉 Question Renumbering Setup Completed Successfully!")
    print("=" * 50)
    print("✅ The automatic question renumbering system is now active.")
    print("✅ All existing question sequences have been cleaned up.")
    print("✅ The trigger will automatically renumber questions when they are deleted.")
    print()
    print("📝 Next steps:")
    print("   - Test deleting questions through your existing API endpoints")
    print("   - Monitor the /question-renumbering/status endpoint for system health")
    print("   - The trigger will work with all existing delete endpoints")

if __name__ == "__main__":
    asyncio.run(main()) 