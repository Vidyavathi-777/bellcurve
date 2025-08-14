# Question Types Documentation

## Overview
This document provides comprehensive information about three question types implemented in the SHSAT system:
1. **Table Grid** - Matrix-style questions with rows and columns
2. **Ray Selector** - Interactive number line with ray selection
3. **DND (Drag and Drop)** - Interactive drag-and-drop assignments

---

## 1. Table Grid Question Type

### Endpoints

#### Create Table Grid Question
- **URL**: `/api/table-grid-questions/create`
- **Method**: `POST`
- **Description**: Creates a new table grid question

#### Get Table Grid Question Details
- **URL**: `/api/table-grid-questions/get-details/{question_id}`
- **Method**: `GET`
- **Description**: Retrieves complete table grid question data

#### Update Table Grid Question
- **URL**: `/api/table-grid-questions/update/{question_id}`
- **Method**: `PUT`
- **Description**: Updates an existing table grid question

### Payload Structure

#### Create/Update Payload
```json
{
  "question": "string",
  "selection_mode": "single" | "multi",
  "row_labels": ["Row 1", "Row 2", "Row 3"],
  "column_labels": ["Column A", "Column B", "Column C"],
  "row_order": [0, 1, 2],
  "column_order": [0, 1, 2],
  "answers": [
    {
      "row_index": 0,
      "column_index": 1,
      "is_correct": true
    }
  ],
  "created_by": "username",
  "last_edited_by": "username"
}
```

#### Response Structure
```json
{
  "id": 123,
  "question": "string",
  "selection_mode": "single",
  "row_labels": ["Row 1", "Row 2"],
  "column_labels": ["Column A", "Column B"],
  "row_order": [0, 1],
  "column_order": [0, 1],
  "answer_matrix": [
    {
      "row_index": 0,
      "column_index": 1,
      "is_correct": true,
      "created_by": "username",
      "last_edited_by": "username",
      "updated_at": "2024-01-01T00:00:00Z"
    }
  ],
  "created_by": "username",
  "last_edited_by": "username",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

### Data Mapping

#### Frontend to Backend Mapping
- **Question Text**: `tgPrompt` → `question`
- **Selection Mode**: `tgSelectionMode` → `selection_mode` 
- **Row Labels**: `tgRowLabels` → `row_labels`
- **Column Labels**: `tgColumnLabels` → `column_labels`
- **Answer Matrix**: `tgAnswerMatrix` → `answers`

#### Database Tables
- **Main Table**: `pre_shsat_questions_clone`
- **Answers Table**: `pre_shsat_table_grid_answers`

### UI Rendering

#### Editor View (Teacher)
- **Component**: `TableGridForm` (`shsat/src/components/question-modal/question-types/TableGridForm.tsx`)
- **Features**:
  - Prompt input field
  - Selection mode toggle (single/multi)
  - Dynamic row/column management
  - Interactive grid for setting correct answers
  - Live preview for student view

#### Student View
- **Component**: `TableGridEditor` (`shsat/src/components/TableGridEditor.tsx`)
- **Features**:
  - Read-only grid display
  - Radio buttons (single mode) or checkboxes (multi mode)
  - Responsive layout

#### Key Frontend Components
1. `QuestionCard.tsx` - Displays table grid in question list
2. `TableGridEditor.tsx` - Main interactive grid component
3. `TableGridForm.tsx` - Creation/editing form
4. `QuestionModal.tsx` - Modal container for editing

---

## 2. Ray Selector Question Type

### Endpoints

#### Create Ray Selector Question
- **URL**: `/api/ray-selector/create`
- **Method**: `POST`
- **Description**: Creates a new ray selector question

#### Get Ray Selector Question
- **URL**: `/api/ray-selector/get/{question_id}`
- **Method**: `GET`
- **Description**: Retrieves ray selector question data

#### Update Ray Selector Question
- **URL**: `/api/ray-selector/update/{question_id}`
- **Method**: `PUT`
- **Description**: Updates an existing ray selector question

### Payload Structure

#### Create/Update Payload
```json
{
  "question": "Select the correct ray on the number line",
  "numberline_min": -10,
  "numberline_max": 10,
  "tick_interval": 1.0,
  "ray_correct_type": "closed_right",
  "ray_correct_position": 5.0,
  "explanation": "Optional explanation text",
  "created_by": "username",
  "last_edited_by": "username"
}
```

#### Response Structure
```json
{
  "status": "success",
  "question": {
    "id": 123,
    "question": "Select the correct ray on the number line",
    "numberline_min": -10,
    "numberline_max": 10,
    "tick_interval": 1.0,
    "ray_correct_type": "closed_right",
    "ray_correct_position": 5.0,
    "explanation": "Optional explanation text",
    "question_type": "RAY_SELECTOR",
    "created_by": "username",
    "last_edited_by": "username",
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z"
  }
}
```

### Data Mapping

#### Frontend to Backend Mapping
- **Question Text**: `rayPrompt` → `question`
- **Number Line Min**: `numberlineMin` → `numberline_min`
- **Number Line Max**: `numberlineMax` → `numberline_max`
- **Tick Interval**: `tickInterval` → `tick_interval`
- **Ray Type**: `rayType` → `ray_correct_type`
- **Ray Position**: `rayEndpoint` → `ray_correct_position`
- **Explanation**: `rayExplanation` → `explanation`

#### Ray Types
- `closed_left`: ◀● (closed endpoint on left)
- `open_left`: ◀○ (open endpoint on left)
- `open_right`: ○▶ (open endpoint on right)
- `closed_right`: ●▶ (closed endpoint on right)

#### Database Table
- **Main Table**: `pre_shsat_questions_clone` (all data stored in main table)

### UI Rendering

#### Editor View (Teacher)
- **Component**: `RaySelectorForm` (`shsat/src/components/question-modal/question-types/RaySelectorForm.tsx`)
- **Features**:
  - Prompt input field
  - Number line configuration (min, max, tick interval)
  - Ray type selection (radio buttons)
  - Endpoint value input
  - Interactive preview with drag-and-drop
  - Explanation field

#### Interactive Preview
- **Component**: `RaySelectorInteractivePreview` (`shsat/src/components/question-modal/ray-selector/RaySelectorInteractivePreview.tsx`)
- **Features**:
  - SVG-based number line rendering
  - Draggable ray endpoint
  - Ray type selection buttons
  - Real-time visual feedback

#### Student View
- **Component**: `RaySelectorStaticPreview` (in `QuestionCard.tsx`)
- **Features**:
  - Clean number line display
  - Ray options grid (all options look the same to student)
  - Interactive selection interface

#### Key Frontend Components
1. `QuestionCard.tsx` - Displays ray selector in question list
2. `RaySelectorForm.tsx` - Creation/editing form
3. `RaySelectorInteractivePreview.tsx` - Interactive preview component
4. `useRaySelectorState.ts` - State management hook

---

## 3. DND (Drag and Drop) Question Type

### Endpoints

#### Create DND Question (Single Assignment)
- **URL**: `/api/pre-shsat/dnd-questions/dnd_single`
- **Method**: `POST`
- **Description**: Creates a new DND question with single assignments

#### Get DND Question
- **URL**: `/api/pre-shsat/dnd-questions/{question_id}`
- **Method**: `GET`
- **Description**: Retrieves complete DND question data

#### Update DND Question
- **URL**: `/api/pre-shsat/dnd-questions/{question_id}`
- **Method**: `PUT`
- **Description**: Updates an existing DND question

#### Alternative Endpoints
- `/api/pre-shsat/dnd-questions/dnd_multi` - Multi-assignment version
- `/api/pre-shsat/dnd-questions/dnd_one_bucket_multi` - Single bucket version

### Payload Structure

#### Create/Update Payload
```json
{
  "question": "Drag the items to the correct categories",
  "buckets": [
    {
      "label": "Bucket 1",
      "bucket_order": 0,
      "created_by": "username",
      "last_edited_by": "username"
    },
    {
      "label": "Bucket 2", 
      "bucket_order": 1,
      "created_by": "username",
      "last_edited_by": "username"
    }
  ],
  "choices": [
    {
      "label": "Choice 1",
      "choice_order": 0,
      "created_by": "username",
      "last_edited_by": "username"
    },
    {
      "label": "Choice 2",
      "choice_order": 1,
      "created_by": "username", 
      "last_edited_by": "username"
    }
  ],
  "assignments": [
    {
      "choice_id": 0,
      "bucket_id": 0
    },
    {
      "choice_id": 1,
      "bucket_id": 1
    }
  ],
  "explanation": "Optional explanation",
  "created_by": "username",
  "last_edited_by": "username"
}
```

#### Response Structure
```json
{
  "question": {
    "id": 123,
    "question": "Drag the items to the correct categories",
    "question_type": "DND",
    "question_category": "two_buckets_single",
    "explanation": "Optional explanation",
    "created_by": "username",
    "last_edited_by": "username"
  },
  "buckets": [
    {
      "id": 456,
      "question_id": 123,
      "label": "Bucket 1",
      "bucket_order": 0,
      "created_by": "username",
      "last_edited_by": "username"
    }
  ],
  "choices": [
    {
      "id": 789,
      "question_id": 123,
      "label": "Choice 1",
      "choice_order": 0,
      "created_by": "username",
      "last_edited_by": "username"
    }
  ],
  "assignments": [
    {
      "question_id": 123,
      "choice_id": 789,
      "bucket_id": 456,
      "created_by": "username",
      "last_edited_by": "username"
    }
  ]
}
```

### Data Mapping

#### Frontend to Backend Mapping
- **Question Text**: `dndQuestion` → `question`
- **Buckets**: `dndBuckets` → `buckets`
- **Choices**: `dndChoices` → `choices`
- **Assignments**: `dndCorrectAssignments` → `assignments` (with ID mapping)
- **Explanation**: `dndExplanation` → `explanation`

#### ID Mapping Logic
The frontend uses array indices (0, 1, 2...) for assignments, but the backend creates database IDs. The mapping happens as follows:
- Frontend sends `choice_id: 0, bucket_id: 1` (array indices)
- Backend maps to actual database IDs: `choice_id: 789, bucket_id: 456`

#### Database Tables
- **Main Table**: `pre_shsat_questions_clone`
- **Buckets Table**: `pre_shsat_dnd_buckets`
- **Choices Table**: `pre_shsat_dnd_choices`
- **Assignments Table**: `pre_shsat_dnd_assignments`

### UI Rendering

#### Editor View (Teacher)
- **Component**: `DragDropForm` (`shsat/src/components/question-modal/question-types/DragDropForm.tsx`)
- **Features**:
  - Question prompt input
  - Dynamic choices management (add/remove)
  - Bucket label editing (2 buckets)
  - Assignment checkboxes for correct answers
  - Live student preview
  - Explanation field

#### Interactive Preview
- **Component**: `DnDPreview` (`shsat/src/components/question-modal/dnd-components/DnDPreview.tsx`)
- **Features**:
  - Drag-and-drop interface using `@dnd-kit/core`
  - Choices pool area
  - Droppable bucket areas
  - Visual feedback during drag operations
  - Snap-to-position functionality

#### Student View (Question Card)
- **Component**: Static preview in `QuestionCard.tsx`
- **Features**:
  - Choices displayed as static pills
  - Bucket areas with labels
  - "Drag choices here" placeholder text

#### Key Frontend Components
1. `QuestionCard.tsx` - Displays DND in question list
2. `DragDropForm.tsx` - Creation/editing form
3. `DnDPreview.tsx` - Interactive preview component
4. `DraggableChoice.tsx` - Individual draggable choice component
5. `DroppableBucket.tsx` - Bucket drop zone component
6. `useDnDState.ts` - State management hook

#### Drag and Drop Libraries
- **Primary**: `@dnd-kit/core` - Main drag and drop functionality
- **Utilities**: `@dnd-kit/utilities` - CSS transforms and helpers
- **Sensors**: `PointerSensor` - Mouse and touch interaction handling

---

## Common Patterns

### State Management
All three question types use similar patterns:
- **Custom Hooks**: Each type has a dedicated state hook (`useTableGridState`, `useRaySelectorState`, `useDnDState`)
- **Validation**: Client-side validation before submission
- **Error Handling**: Comprehensive error states and user feedback

### Authentication & Audit
All endpoints require:
- `created_by`: Username of creator
- `last_edited_by`: Username of last editor
- Timestamps are automatically managed by the backend

### Frontend Architecture
- **Modular Components**: Each question type has dedicated form and preview components
- **Shared Modal**: All types use the same `QuestionModal` container
- **Type Safety**: TypeScript interfaces for all data structures
- **Consistent API**: Similar patterns for create/read/update operations

### Error Handling
- **Frontend**: Toast notifications using `sonner`
- **Backend**: Detailed error messages with HTTP status codes
- **Validation**: Both client-side and server-side validation

---

## Complete Code Implementation

📋 **For complete code implementation of all three question types, see**: [`Question_Types_Code_Implementation.md`](./Question_Types_Code_Implementation.md)

This comprehensive code file contains:
- **Full backend API routes** for all three question types
- **Complete frontend components** including forms, previews, and interactive elements
- **State management hooks** and TypeScript types
- **Data models and validation** logic
- **Usage examples** with sample payloads
- **Key implementation notes** and best practices

The code implementation file provides all the actual source code needed to understand, maintain, or extend these question types. 