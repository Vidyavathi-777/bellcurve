# Equation Calculator Question Type

## Overview

The Equation Calculator question type allows teachers to create mathematical questions where students can enter mathematical expressions using a dedicated equation editor. This is NOT a calculator - it only accepts text input in mathematical formats.

## Features

- **Multiple Correct Answers**: Support for multiple equivalent correct expressions
- **Primary Answer**: One answer can be marked as primary for display purposes
- **Image Support**: Questions can include images/diagrams
- **Validation**: Ensures at least one correct answer is provided
- **Audit Trail**: Tracks who created and last edited questions
- **Efficient Storage**: Uses existing JSONB fields for data storage

## Database Schema

### Tables Used

**pre_shsat_questions_clone** (existing table)
- Extended to support `EQUATION_CALCULATOR` question type
- Uses existing `choices` JSONB field to store multiple answers
- Uses existing `correct_answer` field for primary answer
- Stores question metadata (text, category, chapter, topic, etc.)

### Data Structure

Equation Calculator questions store their answers in the `choices` JSONB field:

```json
{
  "choices": {
    "equation_answers": [
      {
        "id": 1,
        "answer": "x = 2",
        "is_primary": true,
        "created_by": "teacher@example.com",
        "last_edited_by": "teacher@example.com"
      },
      {
        "id": 2,
        "answer": "2",
        "is_primary": false,
        "created_by": "teacher@example.com",
        "last_edited_by": "teacher@example.com"
      }
    ]
  },
  "correct_answer": "x = 2"
}
```

### Constraints

- Only one primary answer per question (enforced by application logic)
- At least one answer required per question
- Maximum 10 answers per question
- Question type must be `EQUATION_CALCULATOR`

## API Endpoints

### Base URL: `/api/pre-shsat`

#### Create Question
```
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
  "question_image_url": "https://example.com/image.jpg",
  "created_by": "teacher@example.com",
  "last_edited_by": "teacher@example.com"
}
```

#### Get Question
```
GET /questions/equation-calculator/{question_id}
```

#### Update Question
```
PUT /questions/equation-calculator/{question_id}
```

#### Delete Question
```
DELETE /questions/equation-calculator/{question_id}
```

#### Search Questions
```
GET /questions/equation-calculator/search?q={search_term}&limit=50&offset=0
```

#### Get Questions by Chapter
```
GET /questions/equation-calculator/chapter/{chapter_number}?limit=50&offset=0
```

#### Get Questions by Topic
```
GET /questions/equation-calculator/topic/{topic_id}?limit=50&offset=0
```

## Unified Question Creation

Equation Calculator questions can also be created through the unified endpoint:

```
POST /api/pre-shsat/questions/add
```

**Request Body:**
```json
{
  "question_type": "EQUATION_CALCULATOR",
  "equation_calculator_question": {
    "question": "Solve for x: 2x + 3 = 7",
    "correct_answers": [
      {
        "answer": "x = 2",
        "is_primary": true
      }
    ],
    "explanation": "Subtract 3 from both sides, then divide by 2",
    "chapter_number": 1,
    "topic_id": 1
  }
}
```

## Models

### EquationCalculatorAnswer
```python
class EquationCalculatorAnswer(BaseModel):
    answer: str = Field(..., description="The mathematical expression as a string")
    is_primary: bool = Field(default=False, description="Whether this is the primary answer")
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
```

### EquationCalculatorQuestionCreate
```python
class EquationCalculatorQuestionCreate(BaseModel):
    question: str = Field(..., description="The question prompt")
    correct_answers: List[EquationCalculatorAnswer] = Field(..., description="List of correct answers")
    explanation: Optional[str] = None
    question_type: str = Field(default="EQUATION_CALCULATOR")
    question_category: str = Field(default="equation_calculator")
    chapter_number: Optional[int] = None
    topic_id: Optional[int] = None
    sub_topic_id: Optional[int] = None
    page_number: Optional[int] = None
    question_number: Optional[int] = None
    question_image_url: Optional[str] = None
    created_by: Optional[str] = None
    last_edited_by: Optional[str] = None
```

## Validation Rules

1. **Question**: Cannot be empty
2. **Correct Answers**: 
   - At least one answer required
   - Maximum 10 answers allowed
   - Each answer cannot be empty
   - At least one answer must be primary (auto-assigned if none specified)
3. **Database Constraints**:
   - Question type must be `EQUATION_CALCULATOR`
   - Foreign key relationships maintained

## Usage Examples

### Creating a Simple Equation Question
```python
from app.services.equation_calculator_service import EquationCalculatorService
from app.models.pre_shsat_question import EquationCalculatorQuestionCreate, EquationCalculatorAnswer

service = EquationCalculatorService()

question_data = EquationCalculatorQuestionCreate(
    question="What is the value of x if 3x + 5 = 14?",
    correct_answers=[
        EquationCalculatorAnswer(answer="x = 3", is_primary=True),
        EquationCalculatorAnswer(answer="3", is_primary=False)
    ],
    explanation="Subtract 5 from both sides: 3x = 9, then divide by 3: x = 3",
    chapter_number=1,
    topic_id=1
)

created_question = await service.create_question(question_data)
```

### Creating a Fraction Question
```python
question_data = EquationCalculatorQuestionCreate(
    question="Simplify the fraction: 8/12",
    correct_answers=[
        EquationCalculatorAnswer(answer="2/3", is_primary=True),
        EquationCalculatorAnswer(answer="\\frac{2}{3}", is_primary=False)
    ],
    explanation="Divide numerator and denominator by 4",
    chapter_number=2,
    topic_id=3
)
```

## Testing

Run the test script to verify the implementation:

```bash
cd shsat-backend
python test_equation_calculator.py
```

## Migration

To apply the database changes:

```sql
-- Run the migration file
\i app/db/migrations/add_equation_calculator_type.sql
```

## Advantages of This Approach

1. **No New Tables**: Uses existing table structure
2. **JSONB Flexibility**: Easy to extend with additional answer metadata
3. **Backward Compatibility**: Works with existing question infrastructure
4. **Performance**: No joins required for answer retrieval
5. **Simplicity**: Single table operations

## Frontend Integration

The frontend should:

1. **Question Creation**: Provide a WYSIWYG math editor for entering correct answers
2. **Live Preview**: Show how the question will appear to students
3. **Validation**: Ensure at least one correct answer is provided
4. **Image Upload**: Allow teachers to attach images to questions
5. **Student Interface**: Display the question with an equation input field

## Future Enhancements

1. **Math Expression Validation**: Validate that answers are valid mathematical expressions
2. **Step-by-Step Solutions**: Support for intermediate steps in solutions
3. **Answer Equivalence**: Automatic detection of equivalent mathematical expressions
4. **Advanced Math Support**: Support for complex mathematical notation (LaTeX, MathML)
5. **Answer Format Options**: Support for different answer formats (fractions, decimals, etc.) 