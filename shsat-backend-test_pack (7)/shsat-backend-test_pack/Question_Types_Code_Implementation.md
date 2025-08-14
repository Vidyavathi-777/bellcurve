# Question Types - Complete Code Implementation

This document contains the complete code implementation for all three question types: Table Grid, Ray Selector, and DND (Drag and Drop).

---

## Table of Contents
- [1. Table Grid Implementation](#1-table-grid-implementation)
- [2. Ray Selector Implementation](#2-ray-selector-implementation) 
- [3. DND (Drag and Drop) Implementation](#3-dnd-drag-and-drop-implementation)

---

## 1. Table Grid Implementation

### Backend Implementation

#### API Routes (`shsat-backend/app/api/routes/table_grid_questions.py`)
```python
from fastapi import APIRouter, HTTPException, Path
from typing import List
from app.db.supabase import supabase
from app.models.pre_shsat_question import TableGridQuestionCreate, TableGridQuestionUpdate, TableGridQuestionOut, TableGridAnswer
import datetime

router = APIRouter()

@router.post("/create", response_model=TableGridQuestionOut)
async def create_table_grid_question(payload: TableGridQuestionCreate):
    # Get the current UTC timestamp
    now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Insert the new question into the database
    q_insert = supabase.table("pre_shsat_questions_clone").insert({
        "question": payload.question,
        "selection_mode": payload.selection_mode,
        "row_labels": payload.row_labels,
        "column_labels": payload.column_labels,
        "row_order": payload.row_order,
        "column_order": payload.column_order,
        "question_type": "TABLE_GRID",
        "question_category": payload.selection_mode,  # single or multi
        "created_by": payload.created_by,
        "last_edited_by": payload.last_edited_by,
        "created_at": now_utc
    }).execute()

    if not q_insert.data or not q_insert.data[0].get("id"):
        raise HTTPException(status_code=500, detail="Failed to create table grid question")

    question_id = q_insert.data[0]["id"]
    answer_rows = []
    for ans in payload.answers:
        answer_rows.append({
            "question_id": question_id,
            "row_index": ans.row_index,
            "column_index": ans.column_index,
            "is_correct": ans.is_correct,
            "created_by": payload.created_by,
            "last_edited_by": payload.last_edited_by
        })

    # Insert the answers into the database
    if answer_rows:
        supabase.table("pre_shsat_table_grid_answers").insert(answer_rows).execute()

    # Fetch the question and answers to return
    q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()
    answers = supabase.table("pre_shsat_table_grid_answers").select("*").eq("question_id", question_id).execute()
    answer_matrix = [TableGridAnswer(**a) for a in answers.data]

    return TableGridQuestionOut(
        id=q.data["id"],
        question=q.data["question"],
        selection_mode=q.data["selection_mode"],
        row_labels=q.data["row_labels"],
        column_labels=q.data["column_labels"],
        row_order=q.data.get("row_order"),
        column_order=q.data.get("column_order"),
        answer_matrix=answer_matrix,
        created_by=q.data.get("created_by", ""),
        last_edited_by=q.data.get("last_edited_by", ""),
        updated_at=q.data.get("updated_at"),
    )

@router.get("/get-details/{question_id}", response_model=TableGridQuestionOut)
async def get_table_grid_question(question_id: int):
    # Fetch the question from the database
    q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()

    if not q.data:
        raise HTTPException(status_code=404, detail="Table grid question not found")

    # Fetch the answers associated with the question
    answers = supabase.table("pre_shsat_table_grid_answers").select("*").eq("question_id", question_id).execute()
    answer_matrix = [TableGridAnswer(**a) for a in answers.data]

    return TableGridQuestionOut(
        id=q.data["id"],
        question=q.data["question"],
        selection_mode=q.data["selection_mode"],
        row_labels=q.data["row_labels"],
        column_labels=q.data["column_labels"],
        row_order=q.data.get("row_order"),
        column_order=q.data.get("column_order"),
        answer_matrix=answer_matrix,
        created_by=q.data.get("created_by", ""),
        last_edited_by=q.data.get("last_edited_by", ""),
        updated_at=q.data.get("updated_at"),
    )

@router.put("/update/{question_id}", response_model=TableGridQuestionOut)
async def update_table_grid_question(
    payload: TableGridQuestionUpdate,
    question_id: int = Path(..., title="The ID of the question", description="Question ID to be updated")
):
    # Log received question_id for debugging
    print(f"Received question_id: {question_id}")
    
    # Get the current UTC timestamp
    now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Update the question in the database
    q_update = supabase.table("pre_shsat_questions_clone").update({
        "question": payload.question,
        "selection_mode": payload.selection_mode,
        "row_labels": payload.row_labels,
        "column_labels": payload.column_labels,
        "row_order": payload.row_order,
        "column_order": payload.column_order,
        "question_category": payload.selection_mode,  # single or multi
        "last_edited_by": payload.last_edited_by,
        "updated_at": now_utc
    }).eq("id", question_id).execute()

    if not q_update.data:
        raise HTTPException(status_code=404, detail="Table grid question not found for update")

    # Delete existing answers for the question
    supabase.table("pre_shsat_table_grid_answers").delete().eq("question_id", question_id).execute()

    # Prepare new answers based on the payload
    answer_rows = []
    for ans in payload.answers:
        answer_rows.append({
            "question_id": question_id,
            "row_index": ans.row_index,
            "column_index": ans.column_index,
            "is_correct": ans.is_correct,
            "created_by": ans.created_by if hasattr(ans, 'created_by') and ans.created_by else payload.last_edited_by,
            "last_edited_by": payload.last_edited_by,
            "updated_at": now_utc
        })
    
    # Insert the new answers into the database
    if answer_rows:
        supabase.table("pre_shsat_table_grid_answers").insert(answer_rows).execute()

    # Fetch the updated question and its associated answers
    q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()
    if not q.data:
        raise HTTPException(status_code=404, detail="Table grid question not found after update")

    answers = supabase.table("pre_shsat_table_grid_answers").select("*").eq("question_id", question_id).execute()
    answer_matrix = [TableGridAnswer(**a) for a in answers.data]

    # Return the updated question with answers
    return TableGridQuestionOut(
        id=q.data["id"],
        question=q.data["question"],
        selection_mode=q.data["selection_mode"],
        row_labels=q.data["row_labels"],
        column_labels=q.data["column_labels"],
        row_order=q.data.get("row_order"),
        column_order=q.data.get("column_order"),
        answer_matrix=answer_matrix,
        created_by=q.data.get("created_by", ""),
        last_edited_by=q.data.get("last_edited_by", ""),
        updated_at=q.data.get("updated_at"),
    )
```

### Frontend Implementation

#### TableGridEditor Component (`shsat/src/components/TableGridEditor.tsx`)
```typescript
import React from 'react';

interface TableGridEditorProps {
  rowLabels: string[];
  columnLabels: string[];
  answerMatrix: { row_index: number; column_index: number; is_correct: boolean }[];
  selectionMode: 'single' | 'multi';
  onRowLabelChange: (idx: number, value: string) => void;
  onColumnLabelChange: (idx: number, value: string) => void;
  onCellToggle: (rowIdx: number, colIdx: number) => void;
  onAddRow: () => void;
  onRemoveRow: (idx: number) => void;
  onAddColumn: () => void;
  onRemoveColumn: (idx: number) => void;
  errors?: string[];
  previewOnly?: boolean;
}

const TableGridEditor: React.FC<TableGridEditorProps> = ({
  rowLabels,
  columnLabels,
  answerMatrix,
  selectionMode,
  onRowLabelChange,
  onColumnLabelChange,
  onCellToggle,
  onAddRow,
  onRemoveRow,
  onAddColumn,
  onRemoveColumn,
  errors = [],
  previewOnly = false,
}) => {
  // Helper to get if a cell is correct
  const isCellCorrect = (rowIdx: number, colIdx: number) =>
    answerMatrix.some(a => a.row_index === rowIdx && a.column_index === colIdx && a.is_correct);

  // Update onCellToggle to enforce single-select logic
  const handleCellToggle = (rowIdx: number, colIdx: number) => {
    if (selectionMode === 'single') {
      // Only one correct per row: remove all for this row, add the new one
      onCellToggle(rowIdx, colIdx);
    } else {
      // Multi-select: toggle
      onCellToggle(rowIdx, colIdx);
    }
  };

  return (
    <div>
      {errors.length > 0 && (
        <div className="mb-2 text-red-600">
          {errors.map((err, i) => (
            <div key={i}>{err}</div>
          ))}
        </div>
      )}
      <div className="w-full overflow-x-auto">
        <table className="min-w-full border border-gray-300 mb-4">
          <thead>
            <tr>
              <th className="border border-gray-300 bg-gray-50"></th>
              {columnLabels.map((col, colIdx) => (
                <th key={colIdx} className="border border-gray-300 bg-gray-50 px-3 py-2">
                  {previewOnly ? (
                    <span>{col}</span>
                  ) : (
                    <div className="flex items-center gap-1">
                      <input
                        type="text"
                        value={col}
                        onChange={e => onColumnLabelChange(colIdx, e.target.value)}
                        className="border rounded px-1 py-0.5 w-32"
                      />
                      <button type="button" onClick={() => onRemoveColumn(colIdx)} disabled={columnLabels.length <= 2} className="text-red-500">×</button>
                    </div>
                  )}
                </th>
              ))}
              {!previewOnly && (
                <th className="border border-gray-300 bg-gray-50">
                  <button type="button" onClick={onAddColumn} className="text-green-600">+ Col</button>
                </th>
              )}
            </tr>
          </thead>
          <tbody>
            {rowLabels.map((row, rowIdx) => (
              <tr key={rowIdx}>
                <td className="border border-gray-300 font-bold px-3 py-2">
                  {previewOnly ? (
                    <span>{row}</span>
                  ) : (
                    <div className="flex items-center gap-1">
                      <input
                        type="text"
                        value={row}
                        onChange={e => onRowLabelChange(rowIdx, e.target.value)}
                        className="border rounded px-1 py-0.5 w-28"
                      />
                      <button type="button" onClick={() => onRemoveRow(rowIdx)} disabled={rowLabels.length <= 1} className="text-red-500">×</button>
                    </div>
                  )}
                </td>
                {columnLabels.map((_, colIdx) => (
                  <td key={colIdx} className="border border-gray-300 text-center">
                    {selectionMode === 'single' ? (
                      <input
                        type="radio"
                        name={`row-${rowIdx}`}
                        checked={previewOnly ? false : isCellCorrect(rowIdx, colIdx)}
                        onChange={() => !previewOnly && handleCellToggle(rowIdx, colIdx)}
                        disabled={previewOnly}
                      />
                    ) : (
                      <input
                        type="checkbox"
                        checked={previewOnly ? false : isCellCorrect(rowIdx, colIdx)}
                        onChange={() => !previewOnly && handleCellToggle(rowIdx, colIdx)}
                        disabled={previewOnly}
                      />
                    )}
                  </td>
                ))}
                {!previewOnly && (
                  <td className="border border-gray-300 text-center">
                    <button type="button" onClick={() => onRemoveRow(rowIdx)} disabled={rowLabels.length <= 1} className="text-red-500">×</button>
                  </td>
                )}
              </tr>
            ))}
            {!previewOnly && (
              <tr>
                <td colSpan={columnLabels.length + 2} className="text-center py-2">
                  <button type="button" onClick={onAddRow} className="text-green-600">+ Row</button>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default TableGridEditor;
```

#### TableGridForm Component (`shsat/src/components/question-modal/question-types/TableGridForm.tsx`)
```typescript
import React from 'react';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Label } from '../../ui/label';
import { DialogFooter } from '../../ui/dialog';
import TableGridEditor from '../../TableGridEditor';

interface TableGridFormProps {
  tgPrompt: string;
  setTgPrompt: (value: string) => void;
  tgSelectionMode: 'single' | 'multi';
  setTgSelectionMode: (value: 'single' | 'multi') => void;
  tgRowLabels: string[];
  tgColumnLabels: string[];
  tgAnswerMatrix: { row_index: number; column_index: number; is_correct: boolean }[];
  handleTgRowLabelChange: (idx: number, value: string) => void;
  handleTgColumnLabelChange: (idx: number, value: string) => void;
  handleTgCellToggle: (rowIdx: number, colIdx: number) => void;
  handleTgAddRow: () => void;
  handleTgRemoveRow: (idx: number) => void;
  handleTgAddColumn: () => void;
  handleTgRemoveColumn: (idx: number) => void;
  tgErrors: string[];
  handleTableGridSave: () => void;
  onClose: () => void;
}

export const TableGridForm: React.FC<TableGridFormProps> = ({
  tgPrompt,
  setTgPrompt,
  tgSelectionMode,
  setTgSelectionMode,
  tgRowLabels,
  tgColumnLabels,
  tgAnswerMatrix,
  handleTgRowLabelChange,
  handleTgColumnLabelChange,
  handleTgCellToggle,
  handleTgAddRow,
  handleTgRemoveRow,
  handleTgAddColumn,
  handleTgRemoveColumn,
  tgErrors,
  handleTableGridSave,
  onClose,
}) => {
  return (
    <div>
      <Label>Prompt</Label>
      <Input value={tgPrompt} onChange={e => setTgPrompt(e.target.value)} placeholder="Enter the table grid prompt" />
      <div className="mt-4">
        <Label>Selection Mode</Label>
        <select value={tgSelectionMode} onChange={e => setTgSelectionMode(e.target.value as 'single' | 'multi')} className="border rounded px-2 py-1 ml-2">
          <option value="single">Single-select (radio)</option>
          <option value="multi">Multi-select (checkbox)</option>
        </select>
      </div>
      <div className="mt-4">
        <TableGridEditor
          rowLabels={tgRowLabels}
          columnLabels={tgColumnLabels}
          answerMatrix={tgAnswerMatrix}
          selectionMode={tgSelectionMode}
          onRowLabelChange={handleTgRowLabelChange}
          onColumnLabelChange={handleTgColumnLabelChange}
          onCellToggle={handleTgCellToggle}
          onAddRow={handleTgAddRow}
          onRemoveRow={handleTgRemoveRow}
          onAddColumn={handleTgAddColumn}
          onRemoveColumn={handleTgRemoveColumn}
          errors={tgErrors}
        />
      </div>
      <div className="mt-4">
        <Label>Live Preview (Student View)</Label>
        <TableGridEditor
          rowLabels={tgRowLabels}
          columnLabels={tgColumnLabels}
          answerMatrix={tgAnswerMatrix}
          selectionMode={tgSelectionMode}
          onRowLabelChange={() => {}}
          onColumnLabelChange={() => {}}
          onCellToggle={() => {}}
          onAddRow={() => {}}
          onRemoveRow={() => {}}
          onAddColumn={() => {}}
          onRemoveColumn={() => {}}
          previewOnly={true}
        />
      </div>
      <DialogFooter className="mt-6">
        <Button variant="outline" onClick={onClose}>Cancel</Button>
        <Button onClick={handleTableGridSave} disabled={tgErrors.length > 0}>Save</Button>
      </DialogFooter>
    </div>
  );
};
```

---

## 2. Ray Selector Implementation

### Backend Implementation

#### API Routes (`shsat-backend/app/api/routes/ray_selector_questions.py`)
```python
from fastapi import APIRouter, HTTPException, Path
from typing import Optional
from app.db.supabase import supabase
from app.models.pre_shsat_question import RaySelectorQuestionCreate, RaySelectorType
import datetime

router = APIRouter()

@router.post("/create", response_model=dict)
async def create_ray_selector_question(payload: RaySelectorQuestionCreate):
    now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    # Insert the new Ray Selector question into the database
    q_insert = supabase.table("pre_shsat_questions_clone").insert({
        "question": payload.question,
        "numberline_min": payload.numberline_min,
        "numberline_max": payload.numberline_max,
        "tick_interval": payload.tick_interval,
        "ray_correct_type": payload.ray_correct_type,
        "ray_correct_position": payload.ray_correct_position,
        "explanation": payload.explanation,
        "question_type": "RAY_SELECTOR",
        "created_by": payload.created_by,
        "last_edited_by": payload.last_edited_by,
        "created_at": now_utc
    }).execute()
    if not q_insert.data or not q_insert.data[0].get("id"):
        raise HTTPException(status_code=500, detail="Failed to create Ray Selector question")
    return {"status": "success", "question": q_insert.data[0]}

@router.get("/get/{question_id}", response_model=dict)
async def get_ray_selector_question(question_id: int):
    q = supabase.table("pre_shsat_questions_clone").select("*", count="exact").eq("id", question_id).single().execute()
    if not q.data:
        raise HTTPException(status_code=404, detail="Ray Selector question not found")
    return q.data

@router.put("/update/{question_id}", response_model=dict)
async def update_ray_selector_question(payload: RaySelectorQuestionCreate, question_id: int = Path(..., title="The ID of the question", description="Question ID to be updated")):
    now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
    q_update = supabase.table("pre_shsat_questions_clone").update({
        "question": payload.question,
        "numberline_min": payload.numberline_min,
        "numberline_max": payload.numberline_max,
        "tick_interval": payload.tick_interval,
        "ray_correct_type": payload.ray_correct_type,
        "ray_correct_position": payload.ray_correct_position,
        "explanation": payload.explanation,
        "question_type": "RAY_SELECTOR",
        "last_edited_by": payload.last_edited_by,
        "updated_at": now_utc
    }).eq("id", question_id).execute()
    if not q_update.data:
        raise HTTPException(status_code=404, detail="Ray Selector question not found for update")
    return {"status": "success", "question": q_update.data[0]}
```

### Frontend Implementation

#### RaySelectorForm Component (`shsat/src/components/question-modal/question-types/RaySelectorForm.tsx`)
```typescript
import React from 'react';
import { Input } from '../../ui/input';
import { Label } from '../../ui/label';
import { Textarea } from '../../ui/textarea';
import { RaySelectorInteractivePreview } from '../ray-selector/RaySelectorInteractivePreview';

interface RaySelectorFormProps {
  rayPrompt: string;
  setRayPrompt: (value: string) => void;
  numberlineMin: string;
  setNumberlineMin: (value: string) => void;
  numberlineMax: string;
  setNumberlineMax: (value: string) => void;
  tickInterval: string;
  setTickInterval: (value: string) => void;
  rayTypes: Array<{ value: string; label: string }>;
  selectedRayType: string | null;
  setSelectedRayType: (value: string | null) => void;
  selectedRayEndpoint: number | null;
  setSelectedRayEndpoint: (value: number | null) => void;
  rayType: string;
  setRayType: (value: string) => void;
  rayEndpoint: string;
  setRayEndpoint: (value: string) => void;
  rayExplanation: string;
  setRayExplanation: (value: string) => void;
  raySelectorValid: boolean;
}

export const RaySelectorForm: React.FC<RaySelectorFormProps> = ({
  rayPrompt,
  setRayPrompt,
  numberlineMin,
  setNumberlineMin,
  numberlineMax,
  setNumberlineMax,
  tickInterval,
  setTickInterval,
  rayTypes,
  selectedRayType,
  setSelectedRayType,
  selectedRayEndpoint,
  setSelectedRayEndpoint,
  rayType,
  setRayType,
  rayEndpoint,
  setRayEndpoint,
  rayExplanation,
  setRayExplanation,
  raySelectorValid,
}) => {
  return (
    <div className="space-y-4">
      <div>
        <Label>Prompt</Label>
        <Input value={rayPrompt} onChange={e => setRayPrompt(e.target.value)} placeholder="Enter the question prompt" />
      </div>
      <div className="flex gap-4">
        <div>
          <Label>Number Line Min</Label>
          <Input 
            type="number" 
            value={numberlineMin} 
            onChange={e => setNumberlineMin(e.target.value)} 
            placeholder="e.g. -10"
          />
        </div>
        <div>
          <Label>Number Line Max</Label>
          <Input 
            type="number" 
            value={numberlineMax} 
            onChange={e => setNumberlineMax(e.target.value)} 
            placeholder="e.g. 10"
          />
        </div>
        <div>
          <Label>Tick Interval</Label>
          <Input 
            type="number" 
            step="any" 
            value={tickInterval} 
            onChange={e => setTickInterval(e.target.value)} 
            placeholder="e.g. 1"
          />
        </div>
      </div>
      <div>
        <Label>Live Preview (Student View)</Label>
        <RaySelectorInteractivePreview
          min={numberlineMin}
          max={numberlineMax}
          tick={tickInterval}
          rayTypes={rayTypes}
          selectedRayType={selectedRayType}
          setSelectedRayType={setSelectedRayType}
          selectedRayEndpoint={selectedRayEndpoint}
          setSelectedRayEndpoint={setSelectedRayEndpoint}
        />
      </div>
      <div>
        <Label>Ray Type (Correct Answer)</Label>
        <div className="flex gap-4 mt-2">
          {rayTypes.map(rt => (
            <label key={rt.value} className="flex items-center gap-2 cursor-pointer">
              <input
                type="radio"
                name="rayType"
                value={rt.value}
                checked={rayType === rt.value}
                onChange={() => setRayType(rt.value)}
              />
              <span className="text-lg">{rt.label}</span>
            </label>
          ))}
        </div>
      </div>
      <div>
        <Label>Endpoint Value (Correct Answer)</Label>
        <Input 
          type="number" 
          step="any" 
          value={rayEndpoint} 
          onChange={e => setRayEndpoint(e.target.value)} 
          placeholder="Enter endpoint value"
        />
        <div className="text-xs text-gray-500 mt-1">Must be between {numberlineMin} and {numberlineMax}</div>
      </div>
      <div>
        <Label>Explanation (optional)</Label>
        <Textarea value={rayExplanation} onChange={e => setRayExplanation(e.target.value)} placeholder="Explanation for the correct ray" />
      </div>
      {!raySelectorValid && (
        <div className="text-red-600 text-sm mt-2">All fields are required. Endpoint must be within number line bounds. Tick interval must be positive. Min must be less than max.</div>
      )}
    </div>
  );
};
```

#### RaySelectorInteractivePreview Component (`shsat/src/components/question-modal/ray-selector/RaySelectorInteractivePreview.tsx`)
```typescript
import React from 'react';

interface RaySelectorInteractivePreviewProps {
  min: string;
  max: string;
  tick: string;
  rayTypes: Array<{ value: string; label: string }>;
  selectedRayType: string | null;
  setSelectedRayType: (value: string | null) => void;
  selectedRayEndpoint: number | null;
  setSelectedRayEndpoint: (value: number | null) => void;
}

export const RaySelectorInteractivePreview: React.FC<RaySelectorInteractivePreviewProps> = ({ 
  min, 
  max, 
  tick, 
  rayTypes, 
  selectedRayType, 
  setSelectedRayType, 
  selectedRayEndpoint, 
  setSelectedRayEndpoint 
}) => {
  // Convert string values to numbers and validate
  const minNum = Number(min);
  const maxNum = Number(max);
  const tickNum = Number(tick);
  
  // Check if values are valid
  const isValidInput = 
    min !== '' && max !== '' && tick !== '' &&
    !isNaN(minNum) && !isNaN(maxNum) && !isNaN(tickNum) &&
    minNum < maxNum && tickNum > 0 && (maxNum - minNum) / tickNum <= 1000; // Prevent too many ticks
  
  if (!isValidInput) {
    return (
      <div className="p-4 border rounded-lg bg-gray-50 text-center">
        <p className="text-gray-500">
          Please enter valid number line values (Min &lt; Max, Tick &gt; 0) to see the preview
        </p>
      </div>
    );
  }
  
  const width = 500;
  const height = 120;
  const padding = 50;
  const lineY = 50;
  const unit = (width - 2 * padding) / (maxNum - minNum);
  const ticks = [];
  
  // Safe tick calculation
  try {
    for (let v = minNum; v <= maxNum + 1e-8; v += tickNum) {
      ticks.push(Number(v.toFixed(8)));
      if (ticks.length > 1000) break; // Safety limit
    }
  } catch (error) {
    return (
      <div className="p-4 border rounded-lg bg-gray-50 text-center">
        <p className="text-red-500">Invalid tick interval. Please use a smaller value.</p>
      </div>
    );
  }

  // Drag logic
  const [dragging, setDragging] = React.useState(false);
  const svgRef = React.useRef(null);

  // Mouse drag handlers
  const handleMouseDown = (e: React.MouseEvent) => {
    if (!selectedRayType) return;
    setDragging(true);
  };
  const handleMouseUp = (e: React.MouseEvent) => {
    setDragging(false);
  };
  const handleMouseMove = (e: React.MouseEvent) => {
    if (!dragging || !selectedRayType) return;
    const svg = svgRef.current;
    if (!svg) return;
    const rect = (svg as HTMLElement).getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    let value = minNum + (mouseX - padding) / unit;
    // Snap to nearest tick
    let closest = ticks.reduce((prev, curr) => Math.abs(curr - value) < Math.abs(prev - value) ? curr : prev);
    // Clamp
    closest = Math.max(minNum, Math.min(maxNum, closest));
    setSelectedRayEndpoint(closest);
  };
  
  // Default endpoint if none
  const endpoint = selectedRayEndpoint ?? 0;
  const endpointX = padding + (endpoint - minNum) * unit;
  
  // Ray configs
  const rayConfigs = [
    { value: 'closed_left', label: '◀●', dir: -1, open: false },
    { value: 'open_left', label: '◀○', dir: -1, open: true },
    { value: 'open_right', label: '○▶', dir: 1, open: true },
    { value: 'closed_right', label: '●▶', dir: 1, open: false },
  ];
  
  return (
    <div>
      <svg
        ref={svgRef}
        width={width}
        height={height}
        style={{ background: '#fff', borderRadius: 8, boxShadow: '0 2px 8px #0001', marginBottom: 16 }}
        onMouseMove={handleMouseMove}
        onMouseDown={handleMouseDown}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        {/* Number line */}
        <line x1={padding} y1={lineY} x2={width - padding} y2={lineY} stroke="#333" strokeWidth="2" />
        
        {/* Ticks and labels */}
        {ticks.map((value, i) => {
          const x = padding + (value - minNum) * unit;
          return (
            <g key={i}>
              <line x1={x} y1={lineY - 5} x2={x} y2={lineY + 5} stroke="#333" strokeWidth="1" />
              <text x={x} y={lineY + 20} textAnchor="middle" fontSize="12" fill="#666">
                {value}
              </text>
            </g>
          );
        })}
        
        {/* Ray rendering */}
        {selectedRayType && selectedRayEndpoint !== null && (() => {
          const config = rayConfigs.find(rc => rc.value === selectedRayType);
          if (!config) return null;
          
          const rayStartX = config.dir === -1 ? 0 : endpointX;
          const rayEndX = config.dir === -1 ? endpointX : width;
          
          return (
            <g>
              {/* Ray line */}
              <line 
                x1={rayStartX} 
                y1={lineY} 
                x2={rayEndX} 
                y2={lineY} 
                stroke="#007bff" 
                strokeWidth="4" 
                opacity="0.7"
              />
              {/* Endpoint */}
              <circle 
                cx={endpointX} 
                cy={lineY} 
                r="6" 
                fill={config.open ? 'white' : '#007bff'} 
                stroke="#007bff" 
                strokeWidth="2"
              />
              {/* Arrow */}
              {config.dir === -1 && (
                <polygon 
                  points={`${rayStartX + 15},${lineY - 6} ${rayStartX},${lineY} ${rayStartX + 15},${lineY + 6}`} 
                  fill="#007bff" 
                />
              )}
              {config.dir === 1 && (
                <polygon 
                  points={`${rayEndX - 15},${lineY - 6} ${rayEndX},${lineY} ${rayEndX - 15},${lineY + 6}`} 
                  fill="#007bff" 
                />
              )}
            </g>
          );
        })()}
      </svg>
      
      {/* Ray type selector */}
      <div className="mb-4">
        <div className="text-sm font-medium mb-2">Select Ray Type:</div>
        <div className="flex gap-2">
          {rayConfigs.map(rc => (
            <button
              key={rc.value}
              className={`flex items-center justify-center h-16 w-24 rounded-md border-2 text-3xl transition-all duration-100 ${
                selectedRayType === rc.value ? 'bg-white border-blue-500' : 'bg-black border-black text-white hover:bg-gray-800'
              }`}
              onClick={() => {
                setSelectedRayType(rc.value);
                setSelectedRayEndpoint(selectedRayEndpoint ?? 0);
              }}
              type="button"
            >
              {rc.label}
            </button>
          ))}
        </div>
      </div>
      <div className="flex justify-center">
        <button
          className="w-32 py-2 rounded-md border-2 border-black bg-white text-black font-semibold text-lg hover:bg-gray-100"
          onClick={() => {
            setSelectedRayType(null);
            setSelectedRayEndpoint(null);
          }}
          type="button"
          disabled={!selectedRayType}
        >
          Remove
        </button>
      </div>
    </div>
  );
};
```

#### useRaySelectorState Hook (`shsat/src/components/question-modal/hooks/useRaySelectorState.ts`)
```typescript
import { useState } from 'react';

export const useRaySelectorState = () => {
  const [rayPrompt, setRayPrompt] = useState('');
  const [numberlineMin, setNumberlineMin] = useState('');
  const [numberlineMax, setNumberlineMax] = useState('');
  const [tickInterval, setTickInterval] = useState('');
  const [rayType, setRayType] = useState('closed_right');
  const [rayEndpoint, setRayEndpoint] = useState('');
  const [rayExplanation, setRayExplanation] = useState('');
  const [selectedRayType, setSelectedRayType] = useState<string | null>(null);
  const [selectedRayEndpoint, setSelectedRayEndpoint] = useState<number | null>(null);

  const rayTypes = [
    { value: 'closed_left', label: '◀●' },
    { value: 'open_left', label: '◀○' },
    { value: 'open_right', label: '○▶' },
    { value: 'closed_right', label: '●▶' },
  ];

  const raySelectorValid =
    typeof rayPrompt === 'string' && rayPrompt.trim().length > 0 &&
    numberlineMin !== '' &&
    numberlineMax !== '' &&
    tickInterval !== '' &&
    !isNaN(Number(numberlineMin)) &&
    !isNaN(Number(numberlineMax)) &&
    !isNaN(Number(tickInterval)) &&
    Number(numberlineMin) < Number(numberlineMax) &&
    Number(tickInterval) > 0 &&
    rayEndpoint !== '' &&
    !isNaN(Number(rayEndpoint)) &&
    Number(rayEndpoint) >= Number(numberlineMin) &&
    Number(rayEndpoint) <= Number(numberlineMax) &&
    !!rayType;

  const resetRaySelectorState = () => {
    setRayPrompt('');
    setNumberlineMin('');
    setNumberlineMax('');
    setTickInterval('');
    setRayType('closed_right');
    setRayEndpoint('');
    setRayExplanation('');
    setSelectedRayType(null);
    setSelectedRayEndpoint(null);
  };

  return {
    rayPrompt,
    setRayPrompt,
    numberlineMin,
    setNumberlineMin,
    numberlineMax,
    setNumberlineMax,
    tickInterval,
    setTickInterval,
    rayType,
    setRayType,
    rayEndpoint,
    setRayEndpoint,
    rayExplanation,
    setRayExplanation,
    selectedRayType,
    setSelectedRayType,
    selectedRayEndpoint,
    setSelectedRayEndpoint,
    rayTypes,
    raySelectorValid,
    resetRaySelectorState,
  };
};
```

---

## 3. DND (Drag and Drop) Implementation

### Backend Implementation

#### API Routes (`shsat-backend/app/api/routes/dnd_questions.py`) - Key Endpoints
```python
from fastapi import APIRouter, HTTPException
from typing import Dict, Any
from app.db.supabase import supabase
from app.models.pre_shsat_question import DnDQuestionCreate

router = APIRouter()

@router.post("/dnd_single", response_model=Dict[str, Any])
async def create_dnd_question(question: DnDQuestionCreate):
    try:
        # 1. Create the question
        question_data = {
            "question": question.question,
            "question_type": "DND",
            "question_category": "two_buckets_single",
            "explanation": question.explanation,
            "created_by": getattr(question, 'created_by', 'system'),
            "last_edited_by": getattr(question, 'last_edited_by', 'system'),
        }
        question_response = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()
        if not question_response.data:
            raise HTTPException(status_code=500, detail="Failed to create question")
        question_id = question_response.data[0]["id"]

        # 2. Create buckets
        bucket_ids = []
        for bucket in question.buckets:
            bucket_data = {
                "question_id": question_id,
                "label": bucket.label,
                "bucket_order": bucket.bucket_order,
                "created_by": getattr(bucket, 'created_by', 'system'),
                "last_edited_by": getattr(bucket, 'last_edited_by', 'system'),
            }
            bucket_response = supabase.table("pre_shsat_dnd_buckets").insert(bucket_data).execute()
            if not bucket_response.data:
                raise HTTPException(status_code=500, detail="Failed to create bucket")
            bucket_ids.append(bucket_response.data[0]["id"])

        # 3. Create choices
        choice_ids = []
        for choice in question.choices:
            choice_data = {
                "question_id": question_id,
                "label": choice.label,
                "choice_order": choice.choice_order,
                "created_by": getattr(choice, 'created_by', 'system'),
                "last_edited_by": getattr(choice, 'last_edited_by', 'system'),
            }
            choice_response = supabase.table("pre_shsat_dnd_choices").insert(choice_data).execute()
            if not choice_response.data:
                raise HTTPException(status_code=500, detail="Failed to create choice")
            choice_ids.append(choice_response.data[0]["id"])

        # 4. Create assignments - map array indices to actual database IDs
        for assignment in question.assignments:
            if assignment.choice_id < len(choice_ids) and assignment.bucket_id < len(bucket_ids):
                actual_choice_id = choice_ids[assignment.choice_id]
                actual_bucket_id = bucket_ids[assignment.bucket_id]
                assignment_data = {
                    "question_id": question_id,
                    "choice_id": actual_choice_id,
                    "bucket_id": actual_bucket_id,
                    "created_by": getattr(assignment, 'created_by', 'system'),
                    "last_edited_by": getattr(assignment, 'last_edited_by', 'system'),
                }
                assignment_response = supabase.table("pre_shsat_dnd_assignments").insert(assignment_data).execute()
                if not assignment_response.data:
                    raise HTTPException(status_code=500, detail="Failed to create assignment")

        # Fetch complete question data
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()

        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating DnD question: {str(e)}")

@router.get("/{question_id}", response_model=Dict[str, Any])
async def get_dnd_question(question_id: int):
    try:
        question_data = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).execute()
        if not question_data.data:
            raise HTTPException(status_code=404, detail="Question not found")
        buckets_data = supabase.table("pre_shsat_dnd_buckets").select("*").eq("question_id", question_id).order("bucket_order").execute()
        choices_data = supabase.table("pre_shsat_dnd_choices").select("*").eq("question_id", question_id).order("choice_order").execute()
        assignments_data = supabase.table("pre_shsat_dnd_assignments").select("*").eq("question_id", question_id).execute()
        return {
            "question": question_data.data[0],
            "buckets": buckets_data.data,
            "choices": choices_data.data,
            "assignments": assignments_data.data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching DnD question: {str(e)}")
```

### Frontend Implementation

#### DragDropForm Component (`shsat/src/components/question-modal/question-types/DragDropForm.tsx`)
```typescript
import React from 'react';
import { Button } from '../../ui/button';
import { Input } from '../../ui/input';
import { Label } from '../../ui/label';
import { Textarea } from '../../ui/textarea';
import { DnDBucket, DnDChoice } from '../types';
import { DnDPreview } from '../dnd-components/DnDPreview';

interface DragDropFormProps {
  dndQuestion: string;
  setDndQuestion: (value: string) => void;
  dndChoices: DnDChoice[];
  updateDndChoice: (idx: number, label: string) => void;
  removeDndChoice: (idx: number) => void;
  addDndChoice: () => void;
  dndBuckets: DnDBucket[];
  updateDndBucket: (idx: number, label: string) => void;
  dndCorrectAssignments: { [bucketIdx: number]: number[] };
  setDndCorrectAssignments: React.Dispatch<React.SetStateAction<{ [bucketIdx: number]: number[] }>>;
  poolChoices: number[];
  setPoolChoices: React.Dispatch<React.SetStateAction<number[]>>;
  previewAssignments: { [bucketIdx: number]: number[] };
  setPreviewAssignments: React.Dispatch<React.SetStateAction<{ [bucketIdx: number]: number[] }>>;
  dndExplanation: string;
  setDndExplanation: (value: string) => void;
  dndSensors?: any;
  setDraggedChoiceData?: any;
  setIsDragOver?: any;
}

// DnD Assignment UI Component
const DnDAssignmentUI: React.FC<{
  dndBuckets: DnDBucket[];
  dndChoices: DnDChoice[];
  dndCorrectAssignments: { [bucketIdx: number]: number[] };
  setDndCorrectAssignments: React.Dispatch<React.SetStateAction<{ [bucketIdx: number]: number[] }>>;
}> = ({ dndBuckets, dndChoices, dndCorrectAssignments, setDndCorrectAssignments }) => (
  <div className="mt-4">
    <Label>Assign Correct Answers (Teacher)</Label>
    <div className="grid grid-cols-2 gap-4">
      {dndBuckets.map((bucket, bucketIdx) => (
        <div key={bucketIdx} className="border rounded p-3 bg-white">
          <div className="font-medium mb-2">{bucket.label}</div>
          <div className="flex flex-col gap-2">
            {dndChoices.map((choice, choiceIdx) => (
              <label key={choiceIdx} className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={dndCorrectAssignments[bucketIdx]?.includes(choiceIdx) || false}
                  onChange={e => {
                    setDndCorrectAssignments(prev => {
                      const arr = prev[bucketIdx] || [];
                      if (e.target.checked) {
                        return { ...prev, [bucketIdx]: [...arr, choiceIdx] };
                      } else {
                        return { ...prev, [bucketIdx]: arr.filter(idx => idx !== choiceIdx) };
                      }
                    });
                  }}
                />
                {choice.label}
              </label>
            ))}
          </div>
        </div>
      ))}
    </div>
  </div>
);

export const DragDropForm: React.FC<DragDropFormProps> = ({
  dndQuestion,
  setDndQuestion,
  dndChoices,
  updateDndChoice,
  removeDndChoice,
  addDndChoice,
  dndBuckets,
  updateDndBucket,
  dndCorrectAssignments,
  setDndCorrectAssignments,
  poolChoices,
  setPoolChoices,
  previewAssignments,
  setPreviewAssignments,
  dndExplanation,
  setDndExplanation,
  dndSensors,
  setDraggedChoiceData,
  setIsDragOver,
}) => {
  return (
    <div className="space-y-4">
      <div>
        <Label>Prompt</Label>
        <Textarea
          value={typeof dndQuestion === 'string' ? dndQuestion : (dndQuestion as any)?.question || ''}
          onChange={e => setDndQuestion(e.target.value)}
          placeholder="Enter the prompt for the drag and drop question"
          className="min-h-[100px]"
        />
      </div>
      <div>
        <Label>Answer Pool</Label>
        <div className="space-y-2 mb-2">
          {dndChoices.map((choice, idx) => (
            <div key={idx} className="flex items-center gap-2">
              <Input
                value={choice.label}
                onChange={e => updateDndChoice(idx, e.target.value)}
                placeholder={`Choice ${idx + 1}`}
              />
              <Button
                type="button"
                variant="ghost"
                size="icon"
                onClick={() => removeDndChoice(idx)}
                disabled={dndChoices.length <= 2}
              >
                ×
              </Button>
            </div>
          ))}
          <Button type="button" variant="outline" size="sm" onClick={addDndChoice}>
            + Add Choice
          </Button>
        </div>
      </div>
      <div>
        <Label>Bucket Labels</Label>
        <div className="grid grid-cols-2 gap-4">
          {dndBuckets.map((bucket, idx) => (
            <div key={idx}>
              <Input
                value={bucket.label}
                onChange={e => updateDndBucket(idx, e.target.value)}
                placeholder={`Bucket ${idx + 1}`}
              />
            </div>
          ))}
        </div>
      </div>
      <DnDAssignmentUI
        dndBuckets={dndBuckets}
        dndChoices={dndChoices}
        dndCorrectAssignments={dndCorrectAssignments}
        setDndCorrectAssignments={setDndCorrectAssignments}
      />
      <div className="mt-4">
        <Label>Live Preview (Student)</Label>
        <DnDPreview
          dndQuestion={dndQuestion}
          dndChoices={dndChoices}
          dndBuckets={dndBuckets}
          poolChoices={poolChoices}
          setPoolChoices={setPoolChoices}
          previewAssignments={previewAssignments}
          setPreviewAssignments={setPreviewAssignments}
          dndSensors={dndSensors}
          setDraggedChoiceData={setDraggedChoiceData}
          setIsDragOver={setIsDragOver}
        />
      </div>
      <div>
        <Label>Explanation (optional)</Label>
        <Textarea
          value={dndExplanation}
          onChange={e => setDndExplanation(e.target.value)}
          placeholder="Explanation for the correct answers"
        />
      </div>
    </div>
  );
};
```

#### useDnDState Hook (`shsat/src/components/question-modal/hooks/useDnDState.ts`)
```typescript
import { useState } from 'react';
import { DnDBucket, DnDChoice } from '../types';

export const useDnDState = () => {
  const [dndQuestion, setDndQuestion] = useState('');
  const [dndBuckets, setDndBuckets] = useState<DnDBucket[]>([
    { label: 'Even Numbers', bucket_order: 0 },
    { label: 'Odd Numbers', bucket_order: 1 }
  ]);
  const [dndChoices, setDndChoices] = useState<DnDChoice[]>([
    { label: '2', choice_order: 0 },
    { label: '3', choice_order: 1 },
    { label: '4', choice_order: 2 },
    { label: '5', choice_order: 3 }
  ]);
  const [dndCorrectAssignments, setDndCorrectAssignments] = useState<{ [bucketIdx: number]: number[] }>({ 0: [], 1: [] });
  const [dndStudentAssignments, setDndStudentAssignments] = useState<{ [bucketIdx: number]: number | null }>({ 0: null, 1: null });
  const [dndExplanation, setDndExplanation] = useState('');
  const [poolChoices, setPoolChoices] = useState<number[]>(() => [0, 1, 2, 3]);
  const [previewAssignments, setPreviewAssignments] = useState<{ [bucketIdx: number]: number[] }>(() => {
    const initial: { [bucketIdx: number]: number[] } = {};
    [0, 1].forEach((idx) => { initial[idx] = []; });
    return initial;
  });

  const addDndChoice = () => {
    setDndChoices([...dndChoices, { label: '', choice_order: dndChoices.length }]);
  };

  const removeDndChoice = (idx: number) => {
    // Remove the choice
    setDndChoices(dndChoices.filter((_, i) => i !== idx));
    
    // Clean up assignments that reference this choice index
    setDndCorrectAssignments(prev => {
      const updated = { ...prev };
      Object.keys(updated).forEach(bucketIdx => {
        const bucketId = Number(bucketIdx);
        // Remove the deleted choice index and adjust remaining indices
        updated[bucketId] = updated[bucketId]
          .filter(choiceIdx => choiceIdx !== idx) // Remove the deleted choice
          .map(choiceIdx => choiceIdx > idx ? choiceIdx - 1 : choiceIdx); // Adjust indices
      });
      return updated;
    });
    
    // Also clean up poolChoices and previewAssignments
    setPoolChoices(prev => 
      prev
        .filter(choiceIdx => choiceIdx !== idx) // Remove the deleted choice
        .map(choiceIdx => choiceIdx > idx ? choiceIdx - 1 : choiceIdx) // Adjust indices
    );
    
    setPreviewAssignments(prev => {
      const updated = { ...prev };
      Object.keys(updated).forEach(bucketIdx => {
        const bucketId = Number(bucketIdx);
        updated[bucketId] = updated[bucketId]
          .filter(choiceIdx => choiceIdx !== idx) // Remove the deleted choice
          .map(choiceIdx => choiceIdx > idx ? choiceIdx - 1 : choiceIdx); // Adjust indices
      });
      return updated;
    });
  };

  const updateDndChoice = (idx: number, label: string) => {
    setDndChoices(dndChoices.map((c, i) =>
      i === idx ? { ...c, label } : c
    ));
  };

  const updateDndBucket = (idx: number, label: string) => {
    setDndBuckets(dndBuckets.map((b, i) =>
      i === idx ? { ...b, label } : b
    ));
  };

  const dndValid =
    typeof dndQuestion === 'string' && dndQuestion.trim().length > 0 &&
    dndBuckets.length === 2 &&
    dndBuckets.every(b => b && typeof b.label === 'string' && b.label.trim().length > 0) &&
    dndChoices.length >= 2 &&
    dndChoices.every(c => c && typeof c.label === 'string' && c.label.trim().length > 0) &&
    dndCorrectAssignments[0]?.length > 0 &&
    dndCorrectAssignments[1]?.length > 0;

  const resetDnDState = () => {
    setDndQuestion('');
    setDndBuckets([
      { label: 'Even Numbers', bucket_order: 0 },
      { label: 'Odd Numbers', bucket_order: 1 }
    ]);
    setDndChoices([
      { label: '2', choice_order: 0 },
      { label: '3', choice_order: 1 },
      { label: '4', choice_order: 2 },
      { label: '5', choice_order: 3 }
    ]);
    setDndCorrectAssignments({ 0: [], 1: [] });
    setDndStudentAssignments({ 0: null, 1: null });
    setDndExplanation('');
  };

  return {
    dndQuestion,
    setDndQuestion,
    dndBuckets,
    setDndBuckets,
    dndChoices,
    setDndChoices,
    dndCorrectAssignments,
    setDndCorrectAssignments,
    dndStudentAssignments,
    setDndStudentAssignments,
    dndExplanation,
    setDndExplanation,
    poolChoices,
    setPoolChoices,
    previewAssignments,
    setPreviewAssignments,
    addDndChoice,
    removeDndChoice,
    updateDndChoice,
    updateDndBucket,
    dndValid,
    resetDnDState,
  };
};
```

#### TypeScript Types (`shsat/src/components/question-modal/types.ts`)
```typescript
// Table Grid Types
export interface TableGridAnswer {
  row_index: number;
  column_index: number;
  is_correct: boolean;
}

// Ray Selector Types
export interface RaySelectorState {
  rayPrompt: string;
  numberlineMin: string;
  numberlineMax: string;
  tickInterval: string;
  rayType: string;
  rayEndpoint: string;
  rayExplanation: string;
  selectedRayType: string | null;
  selectedRayEndpoint: number | null;
}

// DND Types
export interface DnDBucket {
  id?: number;
  label: string;
  bucket_order: number;
}

export interface DnDChoice {
  id?: number;
  label: string;
  choice_order: number;
}

export interface DnDAssignment {
  choice_id: number;
  bucket_id: number;
}

// Question Types
export const QUESTION_TYPES = [
  { value: 'MC', label: 'Multiple Choice' },
  { value: 'MA', label: 'Multi-Answer' },
  { value: 'TF', label: 'True/False' },
  { value: 'HOT_TEXT', label: 'Hot Text' },
  { value: 'BLANK', label: 'Blank' },
  { value: 'DND', label: 'Drag and Drop (Single Assignment)' },
  { value: 'TABLE_GRID', label: 'Table Grid (Matrix)' },
  { value: 'RAY_SELECTOR', label: 'Ray Selector' },
];
```

---

## Usage Examples

### Creating a Table Grid Question
```typescript
const tableGridPayload = {
  question: "Select the correct answers for each row",
  selection_mode: "single",
  row_labels: ["Row 1", "Row 2"],
  column_labels: ["Option A", "Option B", "Option C"],
  row_order: [0, 1],
  column_order: [0, 1, 2],
  answers: [
    { row_index: 0, column_index: 1, is_correct: true },
    { row_index: 1, column_index: 2, is_correct: true }
  ],
  created_by: "teacher_username",
  last_edited_by: "teacher_username"
};

const response = await fetch(`${API_URL}/api/table-grid-questions/create`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(tableGridPayload)
});
```

### Creating a Ray Selector Question
```typescript
const raySelectorPayload = {
  question: "Select the ray that represents x > 5",
  numberline_min: -10,
  numberline_max: 10,
  tick_interval: 1.0,
  ray_correct_type: "open_right",
  ray_correct_position: 5.0,
  explanation: "Since x > 5, we use an open circle at 5 pointing right",
  created_by: "teacher_username",
  last_edited_by: "teacher_username"
};

const response = await fetch(`${API_URL}/api/ray-selector/create`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(raySelectorPayload)
});
```

### Creating a DND Question
```typescript
const dndPayload = {
  question: "Drag the numbers to the correct categories",
  buckets: [
    { label: "Even Numbers", bucket_order: 0, created_by: "teacher", last_edited_by: "teacher" },
    { label: "Odd Numbers", bucket_order: 1, created_by: "teacher", last_edited_by: "teacher" }
  ],
  choices: [
    { label: "2", choice_order: 0, created_by: "teacher", last_edited_by: "teacher" },
    { label: "3", choice_order: 1, created_by: "teacher", last_edited_by: "teacher" },
    { label: "4", choice_order: 2, created_by: "teacher", last_edited_by: "teacher" },
    { label: "5", choice_order: 3, created_by: "teacher", last_edited_by: "teacher" }
  ],
  assignments: [
    { choice_id: 0, bucket_id: 0 }, // 2 → Even Numbers
    { choice_id: 1, bucket_id: 1 }, // 3 → Odd Numbers
    { choice_id: 2, bucket_id: 0 }, // 4 → Even Numbers
    { choice_id: 3, bucket_id: 1 }  // 5 → Odd Numbers
  ],
  explanation: "Even numbers are divisible by 2, odd numbers are not",
  created_by: "teacher_username",
  last_edited_by: "teacher_username"
};

const response = await fetch(`${API_URL}/api/pre-shsat/dnd-questions/dnd_single`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(dndPayload)
});
```

---

## Key Implementation Notes

1. **Table Grid**: Uses a matrix structure with radio buttons (single) or checkboxes (multi)
2. **Ray Selector**: SVG-based rendering with interactive drag functionality  
3. **DND**: Uses @dnd-kit library with complex ID mapping between frontend indices and database IDs
4. **State Management**: Each type has dedicated custom hooks for state management
5. **Validation**: Both client-side and server-side validation for all question types
6. **Audit Trail**: All operations track created_by and last_edited_by fields

---

## Complete Preview Components

### RaySelectorInteractivePreview Component
```typescript
import React from 'react';

interface RaySelectorInteractivePreviewProps {
  min: string;
  max: string;
  tick: string;
  rayTypes: Array<{ value: string; label: string }>;
  selectedRayType: string | null;
  setSelectedRayType: (value: string | null) => void;
  selectedRayEndpoint: number | null;
  setSelectedRayEndpoint: (value: number | null) => void;
}

export const RaySelectorInteractivePreview: React.FC<RaySelectorInteractivePreviewProps> = ({ 
  min, 
  max, 
  tick, 
  rayTypes, 
  selectedRayType, 
  setSelectedRayType, 
  selectedRayEndpoint, 
  setSelectedRayEndpoint 
}) => {
  // Convert string values to numbers and validate
  const minNum = Number(min);
  const maxNum = Number(max);
  const tickNum = Number(tick);
  
  // Check if values are valid
  const isValidInput = 
    min !== '' && max !== '' && tick !== '' &&
    !isNaN(minNum) && !isNaN(maxNum) && !isNaN(tickNum) &&
    minNum < maxNum && tickNum > 0 && (maxNum - minNum) / tickNum <= 1000; // Prevent too many ticks
  
  if (!isValidInput) {
    return (
      <div className="p-4 border rounded-lg bg-gray-50 text-center">
        <p className="text-gray-500">
          Please enter valid number line values (Min &lt; Max, Tick &gt; 0) to see the preview
        </p>
      </div>
    );
  }
  
  const width = 500;
  const height = 120;
  const padding = 50;
  const lineY = 50;
  const unit = (width - 2 * padding) / (maxNum - minNum);
  const ticks = [];
  
  // Safe tick calculation
  try {
    for (let v = minNum; v <= maxNum + 1e-8; v += tickNum) {
      ticks.push(Number(v.toFixed(8)));
      if (ticks.length > 1000) break; // Safety limit
    }
  } catch (error) {
    return (
      <div className="p-4 border rounded-lg bg-gray-50 text-center">
        <p className="text-red-500">Invalid tick interval. Please use a smaller value.</p>
      </div>
    );
  }

  // Drag logic
  const [dragging, setDragging] = React.useState(false);
  const svgRef = React.useRef(null);

  // Mouse drag handlers
  const handleMouseDown = (e: React.MouseEvent) => {
    if (!selectedRayType) return;
    setDragging(true);
  };
  const handleMouseUp = (e: React.MouseEvent) => {
    setDragging(false);
  };
  const handleMouseMove = (e: React.MouseEvent) => {
    if (!dragging || !selectedRayType) return;
    const svg = svgRef.current;
    if (!svg) return;
    const rect = (svg as HTMLElement).getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    let value = minNum + (mouseX - padding) / unit;
    // Snap to nearest tick
    let closest = ticks.reduce((prev, curr) => Math.abs(curr - value) < Math.abs(prev - value) ? curr : prev);
    // Clamp
    closest = Math.max(minNum, Math.min(maxNum, closest));
    setSelectedRayEndpoint(closest);
  };
  
  // Default endpoint if none
  const endpoint = selectedRayEndpoint ?? 0;
  const endpointX = padding + (endpoint - minNum) * unit;
  
  // Ray configs
  const rayConfigs = [
    { value: 'closed_left', label: '◀●', dir: -1, open: false },
    { value: 'open_left', label: '◀○', dir: -1, open: true },
    { value: 'open_right', label: '○▶', dir: 1, open: true },
    { value: 'closed_right', label: '●▶', dir: 1, open: false },
  ];
  
  return (
    <div>
      <svg
        ref={svgRef}
        width={width}
        height={height}
        style={{ background: '#fff', borderRadius: 8, boxShadow: '0 2px 8px #0001', marginBottom: 16 }}
        onMouseMove={handleMouseMove}
        onMouseDown={handleMouseDown}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        {/* Number line */}
        <line x1={padding} y1={lineY} x2={width - padding} y2={lineY} stroke="#333" strokeWidth="2" />
        
        {/* Ticks and labels */}
        {ticks.map((value, i) => {
          const x = padding + (value - minNum) * unit;
          return (
            <g key={i}>
              <line x1={x} y1={lineY - 5} x2={x} y2={lineY + 5} stroke="#333" strokeWidth="1" />
              <text x={x} y={lineY + 20} textAnchor="middle" fontSize="12" fill="#666">
                {value}
              </text>
            </g>
          );
        })}
        
        {/* Ray rendering */}
        {selectedRayType && selectedRayEndpoint !== null && (() => {
          const config = rayConfigs.find(rc => rc.value === selectedRayType);
          if (!config) return null;
          
          const rayStartX = config.dir === -1 ? 0 : endpointX;
          const rayEndX = config.dir === -1 ? endpointX : width;
          
          return (
            <g>
              {/* Ray line */}
              <line 
                x1={rayStartX} 
                y1={lineY} 
                x2={rayEndX} 
                y2={lineY} 
                stroke="#007bff" 
                strokeWidth="4" 
                opacity="0.7"
              />
              {/* Endpoint */}
              <circle 
                cx={endpointX} 
                cy={lineY} 
                r="6" 
                fill={config.open ? 'white' : '#007bff'} 
                stroke="#007bff" 
                strokeWidth="2"
              />
              {/* Arrow */}
              {config.dir === -1 && (
                <polygon 
                  points={`${rayStartX + 15},${lineY - 6} ${rayStartX},${lineY} ${rayStartX + 15},${lineY + 6}`} 
                  fill="#007bff" 
                />
              )}
              {config.dir === 1 && (
                <polygon 
                  points={`${rayEndX - 15},${lineY - 6} ${rayEndX},${lineY} ${rayEndX - 15},${lineY + 6}`} 
                  fill="#007bff" 
                />
              )}
            </g>
          );
        })()}
      </svg>
      
      {/* Ray type selector */}
      <div className="mb-4">
        <div className="text-sm font-medium mb-2">Select Ray Type:</div>
        <div className="flex gap-2">
          {rayConfigs.map(rc => (
            <button
              key={rc.value}
              className={`flex items-center justify-center h-16 w-24 rounded-md border-2 text-3xl transition-all duration-100 ${
                selectedRayType === rc.value ? 'bg-white border-blue-500' : 'bg-black border-black text-white hover:bg-gray-800'
              }`}
              onClick={() => {
                setSelectedRayType(rc.value);
                setSelectedRayEndpoint(selectedRayEndpoint ?? 0);
              }}
              type="button"
            >
              {rc.label}
            </button>
          ))}
        </div>
      </div>
      <div className="flex justify-center">
        <button
          className="w-32 py-2 rounded-md border-2 border-black bg-white text-black font-semibold text-lg hover:bg-gray-100"
          onClick={() => {
            setSelectedRayType(null);
            setSelectedRayEndpoint(null);
          }}
          type="button"
          disabled={!selectedRayType}
        >
          Remove
        </button>
      </div>
    </div>
  );
};
```

### Supporting DnD Components

**DraggableChoice Component**:
```typescript
import React from 'react';
import { useDraggable } from '@dnd-kit/core';
import { CSS } from '@dnd-kit/utilities';
import { DraggableChoiceProps } from '../types';

export const DraggableChoice: React.FC<DraggableChoiceProps> = ({ id, label, isDragging, isInBucket }) => {
  const { attributes, listeners, setNodeRef, transform } = useDraggable({
    id: id,
  });

  const style = transform ? {
    transform: CSS.Transform.toString(transform),
  } : undefined;

  return (
    <div
      ref={setNodeRef}
      style={style}
      {...listeners}
      {...attributes}
      className={`bg-gray-100 text-gray-800 px-3 py-1 rounded cursor-move ${
        isDragging ? 'opacity-50 shadow-lg' : ''
      } ${isInBucket ? 'bg-blue-100' : ''}`}
    >
      {label}
    </div>
  );
};
```

**DroppableBucket Component**:
```typescript
import React from 'react';
import { useDroppable } from '@dnd-kit/core';
import { DroppableBucketProps } from '../types';

export const DroppableBucket: React.FC<DroppableBucketProps> = ({ id, label, assignedChoice, isOver, children }) => {
  const { setNodeRef } = useDroppable({
    id: `bucket-${id}`,
  });

  return (
    <div
      ref={setNodeRef}
      className={`border rounded p-3 bg-white ${
        isOver ? 'bg-blue-50 border-blue-300' : ''
      }`}
    >
      <div className="font-medium mb-2">{label}</div>
      <div className="min-h-[100px] border-2 border-dashed rounded p-2">
        {assignedChoice && (
          <div className="bg-blue-100 text-blue-800 px-3 py-1 rounded inline-block">
            {assignedChoice.label}
          </div>
        )}
      </div>
      {children}
    </div>
  );
};
```

---

## UI Libraries Summary

### **Question Type Rendering Libraries**:
- **Table Grid**: Native HTML `<table>` elements + **Tailwind CSS** + **shadcn/ui**
- **Ray Selector**: **Native SVG** graphics + **Tailwind CSS** + **shadcn/ui**  
- **DND**: **@dnd-kit library** + **Tailwind CSS** + **shadcn/ui**

### **Core Framework**:
- **React 18.3.1** - Primary UI framework
- **TypeScript** - Type safety
- **Tailwind CSS 3.4.11** - Utility-first styling
- **shadcn/ui** - Component library built on **Radix UI** primitives

### **Specialized Libraries**:
- **@dnd-kit** (v6.3.1) - Modern drag-and-drop for DND questions
- **@radix-ui/react-*** - Accessible headless UI components
- **Framer Motion** - Animations and transitions
- **Lucide React** - Icon library