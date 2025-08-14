# Equation Calculator API Documentation

## Overview
This document describes the API endpoints for managing Equation Calculator questions in both Pre-SHSAT and Test Pack contexts.

## Table of Contents
1. [Pre-SHSAT Equation Calculator](#pre-shsat-equation-calculator)
2. [Test Pack Equation Calculator](#test-pack-equation-calculator)
3. [Data Models](#data-models)
4. [Validation Rules](#validation-rules)
5. [Error Handling](#error-handling)

---

## Pre-SHSAT Equation Calculator

### Base URL
```
http://localhost:8000/api/pre-shsat
```

### Endpoints

#### 1. Create Question
```http
POST /questions/equation-calculator
```

**Request Body:**
```json
{
  "question": "Solve for x: 2x + 3 = 7",
  "correct_answers": [
    {
      "answer": "x = 2",
      "is_primary": true,
      "created_by": "teacher@example.com"
    },
    {
      "answer": "2",
      "is_primary": false,
      "created_by": "teacher@example.com"
    }
  ],
  "explanation": "Subtract 3 from both sides: 2x = 4, then divide by 2: x = 2",
  "chapter_number": 1,
  "topic_id": 1,
  "sub_topic_id": 2,
  "page_number": 15,
  "question_number": 5,
  "question_image_url": "https://example.com/diagram.jpg",
  "created_by": "teacher@example.com",
  "last_edited_by": "teacher@example.com"
}
```

#### 2. Get Question
```http
GET /questions/equation-calculator/{question_id}
```

#### 3. Update Question
```http
PUT /questions/equation-calculator/{question_id}
```

**Request Body:**
```json
{
  "question": "Solve for x: 2x + 3 = 7 (Updated)",
  "correct_answers": [
    {
      "answer": "x = 2",
      "is_primary": true,
      "created_by": "teacher@example.com"
    },
    {
      "answer": "\\frac{4}{2}",
      "is_primary": false,
      "created_by": "teacher@example.com"
    }
  ],
  "explanation": "Updated explanation",
  "question_image_url": "https://example.com/updated-diagram.jpg",
  "last_edited_by": "teacher@example.com"
}
```

#### 4. Delete Question
```http
DELETE /questions/equation-calculator/{question_id}
```

#### 5. Search Questions
```http
GET /questions/equation-calculator/search?q={query}&limit={limit}&offset={offset}
```

#### 6. Get Questions by Chapter
```http
GET /questions/equation-calculator/chapter/{chapter_number}?limit={limit}&offset={offset}
```

#### 7. Get Questions by Topic
```http
GET /questions/equation-calculator/topic/{topic_id}?limit={limit}&offset={offset}
```

---

## Test Pack Equation Calculator

### Base URL
```
http://localhost:8000/api/test-pack
```

### Endpoints

#### 1. Create Question
```http
POST /equation-calculator/create
```

**Request Body:**
```json
{
  "question": "What is the value of x if 3x + 5 = 14?",
  "correct_answers": [
    {
      "answer": "x = 3",
      "is_primary": true,
      "created_by": "teacher@example.com"
    },
    {
      "answer": "3",
      "is_primary": false,
      "created_by": "teacher@example.com"
    },
    {
      "answer": "x = 3.0",
      "is_primary": false,
      "created_by": "teacher@example.com"
    }
  ],
  "test_id": 1,
  "question_number": 10,
  "page_number": 15,
  "question_image_url": "https://example.com/test-diagram.jpg",
  "is_active": true,
  "subject": "Mathematics",
  "difficulty": 3,
  "question_category_id": 1,
  "created_by": "teacher@example.com",
  "last_edited_by": "teacher@example.com"
}
```

#### 2. Get Question
```http
GET /equation-calculator/get/{question_id}
```

#### 3. Update Question
```http
PUT /equation-calculator/update/{question_id}
```

**Request Body:**
```json
{
  "question": "What is the value of x if 3x + 5 = 14? (Updated)",
  "correct_answers": [
    {
      "answer": "x = 3",
      "is_primary": true,
      "created_by": "teacher@example.com"
    },
    {
      "answer": "\\frac{9}{3}",
      "is_primary": false,
      "created_by": "teacher@example.com"
    }
  ],
  "question_image_url": "https://example.com/updated-test-diagram.jpg",
  "is_active": true,
  "subject": "Mathematics",
  "difficulty": 4,
  "question_category_id": 2,
  "last_edited_by": "teacher@example.com"
}
```

#### 4. Delete Question
```http
DELETE /equation-calculator/delete/{question_id}
```

#### 5. Search Questions
```http
GET /equation-calculator/search?q={query}&limit={limit}&offset={offset}
```

#### 6. Get Questions by Test
```http
GET /equation-calculator/all?test_id={test_id}&limit={limit}&offset={offset}
```

#### 7. Get All Questions
```http
GET /equation-calculator/all?limit={limit}&offset={offset}
```

---

## Data Models

### Pre-SHSAT Models

#### EquationCalculatorAnswer
```json
{
  "answer": "string (required)",
  "is_primary": "boolean (default: false)",
  "created_by": "string (optional)",
  "last_edited_by": "string (optional)"
}
```

#### EquationCalculatorQuestionCreate
```json
{
  "question": "string (required)",
  "correct_answers": "array of EquationCalculatorAnswer (required)",
  "explanation": "string (optional)",
  "question_type": "string (default: 'EQUATION_CALCULATOR')",
  "question_category": "string (default: 'equation_calculator')",
  "chapter_number": "integer (optional)",
  "topic_id": "integer (optional)",
  "sub_topic_id": "integer (optional)",
  "page_number": "integer (optional)",
  "question_number": "integer (optional)",
  "question_image_url": "string (optional)",
  "created_by": "string (optional)",
  "last_edited_by": "string (optional)"
}
```

### Test Pack Models

#### TestPackEquationCalculatorAnswer
```json
{
  "answer": "string (required)",
  "is_primary": "boolean (default: false)",
  "created_by": "string (optional)",
  "last_edited_by": "string (optional)"
}
```

#### TestPackEquationCalculatorQuestionCreate
```json
{
  "question": "string (required)",
  "correct_answers": "array of TestPackEquationCalculatorAnswer (required)",
  "test_id": "integer (optional)",
  "question_number": "integer (optional)",
  "page_number": "integer (optional)",
  "question_image_url": "string (optional)",
  "is_active": "boolean (default: true)",
  "subject": "string (optional)",
  "difficulty": "integer (1-5, default: 3)",
  "question_type": "integer (optional)",
  "question_category_id": "integer (optional)",
  "created_by": "string (optional)",
  "last_edited_by": "string (optional)"
}
```

#### TestPackEquationCalculatorQuestionOut
```json
{
  "id": "integer (primary key)",
  "question_id": "integer (bigint field, auto-generated)",
  "question": "string",
  "correct_answers": "array of TestPackEquationCalculatorAnswerOut",
  "test_id": "integer (optional)",
  "question_number": "integer (optional)",
  "page_number": "integer (optional)",
  "question_image_url": "string (optional)",
  "is_active": "boolean",
  "subject": "string (optional)",
  "difficulty": "integer (optional)",
  "question_type": "integer (optional)",
  "question_category_id": "integer (optional)",
  "created_by": "string (optional)",
  "last_edited_by": "string (optional)",
  "created_at": "datetime (optional)",
  "updated_at": "datetime (optional)"
}
```

---

## Validation Rules

### General Rules
1. **Question**: Cannot be empty or null
2. **Correct Answers**: At least one answer is required
3. **Primary Answer**: At least one answer must be marked as primary
4. **Duplicate Answers**: No duplicate answers are allowed (case-insensitive)

### Test Pack Specific Rules
1. **Difficulty**: Must be between 1 and 5 (inclusive)
2. **Is Active**: Boolean field indicating if the question is active
3. **Subject**: Optional string field for categorizing questions
4. **Question Type**: Automatically set to the EQUATION_CALCULATOR type ID (51)
5. **Question Category ID**: Optional integer field for categorizing questions

### Answer Validation
1. **Answer Text**: Cannot be empty or contain only whitespace
2. **Primary Flag**: At least one answer must have `is_primary: true`
3. **Uniqueness**: All answers must be unique (case-insensitive comparison)

---

## Error Handling

### Common Error Responses

#### 400 Bad Request
```json
{
  "detail": "Validation error message"
}
```

#### 404 Not Found
```json
{
  "detail": "Question with question_id {id} not found"
}
```

#### 422 Unprocessable Entity
```json
{
  "detail": [
    {
      "loc": ["body", "correct_answers"],
      "msg": "At least one correct answer is required",
      "type": "value_error"
    }
  ]
}
```

#### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## Database Schema

### Pre-SHSAT Questions
- **Table**: `public.pre_shsat_questions_clone`
- **Question Type**: `'EQUATION_CALCULATOR'`
- **Answers Storage**: JSONB in `choices` field
- **Primary Answer**: Stored in `correct_answer` field

### Test Pack Questions
- **Table**: `dev.test_pack_questions`
- **Question Type**: Integer ID referencing `dev.test_pack_question_type` (ID: 51)
- **Answers Storage**: JSONB in `choices` field
- **Primary Answer**: Stored in `correct_answer` field
- **Additional Fields**: `is_active`, `subject`, `difficulty`, `question_category_id`
- **Question ID**: Auto-generated `question_id` (bigint) field for external references

---

## Usage Examples

### Creating a Simple Equation Question
```bash
curl -X POST "http://localhost:8000/api/pre-shsat/questions/equation-calculator" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Solve for x: x + 5 = 10",
    "correct_answers": [
      {
        "answer": "x = 5",
        "is_primary": true,
        "created_by": "teacher@example.com"
      }
    ],
    "created_by": "teacher@example.com"
  }'
```

### Creating a Test Pack Question with All Fields
```bash
curl -X POST "http://localhost:8000/api/test-pack/equation-calculator/create" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Solve the quadratic equation: x² - 4 = 0",
    "correct_answers": [
      {
        "answer": "x = 2, x = -2",
        "is_primary": true,
        "created_by": "teacher@example.com"
      },
      {
        "answer": "x = ±2",
        "is_primary": false,
        "created_by": "teacher@example.com"
      }
    ],
    "test_id": 1,
    "is_active": true,
    "subject": "Mathematics",
    "difficulty": 4,
    "question_category_id": 1,
    "created_by": "teacher@example.com"
  }'
```

### Getting a Test Pack Question
```bash
curl -X GET "http://localhost:8000/api/test-pack/equation-calculator/get/123456"
```

### Updating a Test Pack Question
```bash
curl -X PUT "http://localhost:8000/api/test-pack/equation-calculator/update/123456" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Updated question text",
    "difficulty": 5,
    "question_category_id": 2,
    "last_edited_by": "teacher@example.com"
  }'
```

### Deleting a Test Pack Question
```bash
curl -X DELETE "http://localhost:8000/api/test-pack/equation-calculator/delete/123456"
```

---

## Notes

1. **Question Type ID**: For test pack questions, the `question_type` field is automatically set to the EQUATION_CALCULATOR type ID (51) from the `dev.test_pack_question_type` table.

2. **Question ID Handling**: 
   - The `id` field is the primary key (serial)
   - The `question_id` field is a bigint that's auto-generated for external references
   - API endpoints use `question_id` for querying (e.g., `/get/{question_id}`)
   - Both fields are returned in the response

3. **Answer Storage**: Multiple correct answers are stored as JSONB in the `choices` field with the structure:
   ```json
   {
     "equation_answers": [
       {
         "id": 1,
         "answer": "x = 2",
         "is_primary": true,
         "created_by": "teacher@example.com"
       }
     ]
   }
   ```

4. **Compatibility**: The primary answer is also stored in the `correct_answer` field for compatibility with existing systems.

5. **Validation**: All validation is performed at the API level using Pydantic models.

6. **Error Messages**: Error messages are descriptive and include field-specific validation details.

7. **Database Queries**: All database operations use `question_id` for querying, following the same pattern as other test pack question types.

8. **Question Category ID**: Optional field for categorizing questions within the test pack system. 