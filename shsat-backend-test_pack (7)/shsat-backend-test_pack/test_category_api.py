#!/usr/bin/env python3
"""
Test script to verify category API changes with multi-level hierarchy
"""
import requests
import json

BASE_URL = "http://localhost:8000"

def test_category_api():
    """Test the category API with multi-level hierarchy"""
    
    print("Testing Category API with Multi-Level Hierarchy...")
    
    # Test 1: Get all categories (no parent_id)
    print("\n1. Testing GET /api/test-pack/categories/get-all (all categories)")
    try:
        response = requests.get(f"{BASE_URL}/api/test-pack/categories/get-all")
        if response.status_code == 200:
            categories = response.json()
            print(f"✅ Success: Retrieved {len(categories)} categories")
            print(f"   Sample categories: {[cat['name'] for cat in categories[:3]]}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    
    # Test 2: Get main topics for Mathematics (parent_id = 867)
    print("\n2. Testing GET /api/test-pack/categories/get-all?parent_id=867 (Mathematics Main Topics)")
    try:
        response = requests.get(f"{BASE_URL}/api/test-pack/categories/get-all?parent_id=867")
        if response.status_code == 200:
            categories = response.json()
            print(f"✅ Success: Retrieved {len(categories)} Mathematics main topics")
            print(f"   Mathematics main topics: {[cat['name'] for cat in categories]}")
            
            # Test 3: Get sub-categories for Arithmetic (parent_id = 861)
            if categories:
                arithmetic_id = None
                for cat in categories:
                    if cat['name'] == 'Arithmetic':
                        arithmetic_id = cat['id']
                        break
                
                if arithmetic_id:
                    print(f"\n3. Testing GET /api/test-pack/categories/get-all?parent_id={arithmetic_id} (Arithmetic Sub-Categories)")
                    try:
                        response = requests.get(f"{BASE_URL}/api/test-pack/categories/get-all?parent_id={arithmetic_id}")
                        if response.status_code == 200:
                            sub_categories = response.json()
                            print(f"✅ Success: Retrieved {len(sub_categories)} Arithmetic sub-categories")
                            print(f"   Arithmetic sub-categories: {[cat['name'] for cat in sub_categories]}")
                        else:
                            print(f"❌ Error: {response.status_code} - {response.text}")
                    except Exception as e:
                        print(f"❌ Exception: {e}")
                else:
                    print("⚠️ Arithmetic not found in Mathematics main topics")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Exception: {e}")
    
    # Test 4: Get main topics for ELA (parent_id = 976)
    print("\n4. Testing GET /api/test-pack/categories/get-all?parent_id=976 (ELA Main Topics)")
    try:
        response = requests.get(f"{BASE_URL}/api/test-pack/categories/get-all?parent_id=976")
        if response.status_code == 200:
            categories = response.json()
            print(f"✅ Success: Retrieved {len(categories)} ELA main topics")
            print(f"   ELA main topics: {[cat['name'] for cat in categories]}")
        else:
            print(f"❌ Error: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Exception: {e}")

def test_hierarchy_flow():
    """Test the complete hierarchy flow"""
    print("\n" + "="*50)
    print("Testing Complete Hierarchy Flow")
    print("="*50)
    
    # Step 1: Get Mathematics main topics
    print("\nStep 1: Getting Mathematics main topics...")
    try:
        response = requests.get(f"{BASE_URL}/api/test-pack/categories/get-all?parent_id=867")
        if response.status_code == 200:
            math_topics = response.json()
            print(f"✅ Found {len(math_topics)} Mathematics main topics")
            
            # Step 2: For each main topic, get its sub-categories
            for topic in math_topics:
                print(f"\nStep 2: Getting sub-categories for '{topic['name']}' (ID: {topic['id']})...")
                try:
                    response = requests.get(f"{BASE_URL}/api/test-pack/categories/get-all?parent_id={topic['id']}")
                    if response.status_code == 200:
                        sub_categories = response.json()
                        print(f"   ✅ Found {len(sub_categories)} sub-categories")
                        if sub_categories:
                            print(f"   📋 Sub-categories: {[cat['name'] for cat in sub_categories]}")
                        else:
                            print("   📋 No sub-categories (leaf node)")
                    else:
                        print(f"   ❌ Error: {response.status_code}")
                except Exception as e:
                    print(f"   ❌ Exception: {e}")
        else:
            print(f"❌ Error: {response.status_code}")
    except Exception as e:
        print(f"❌ Exception: {e}")

if __name__ == "__main__":
    test_category_api()
    test_hierarchy_flow() 