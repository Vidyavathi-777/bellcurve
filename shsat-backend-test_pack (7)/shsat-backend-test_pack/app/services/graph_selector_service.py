from typing import List, Optional
from app.db.supabase import supabase
from app.models.pre_shsat_question import (
    GraphSelectorQuestionCreate,
    GraphSelectorQuestionUpdate,
    GraphSelectorQuestionOut,
    GraphSelectorPointOut
)
import datetime
from fastapi import HTTPException


class GraphSelectorService:
    """Service class for Graph Selector question operations"""

    @staticmethod
    async def create_question(payload: GraphSelectorQuestionCreate) -> GraphSelectorQuestionOut:
        """Create a new graph selector question with points"""
        try:
            now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()

            # Insert the main question into the database
            question_data = {
                "question": payload.question,
                "x_min": payload.x_min,
                "x_max": payload.x_max,
                "y_min": payload.y_min,
                "y_max": payload.y_max,
                "max_selectable_points": payload.max_selectable_points,
                "graph_instruction": payload.graph_instruction,
                "graph_type": payload.graph_type,
                "show_axes": payload.show_axes,
                "show_labels": payload.show_labels,
                "snap_to_grid": payload.snap_to_grid,
                "grid_interval": payload.grid_interval,
                "x_axis_label": payload.x_axis_label,
                "y_axis_label": payload.y_axis_label,
                "explanation": payload.explanation,
                "question_type": "GRAPH_SELECTOR",
                "created_by": payload.created_by,
                "last_edited_by": payload.last_edited_by,
                "created_at": now_utc
            }

            q_insert = supabase.table("pre_shsat_questions_clone").insert(question_data).execute()

            if not q_insert.data or not q_insert.data[0].get("id"):
                raise HTTPException(status_code=500, detail="Failed to create graph selector question")

            question_id = q_insert.data[0]["id"]

            # Insert the points
            if payload.points:
                point_rows = []
                for point in payload.points:
                    point_rows.append({
                        "question_id": question_id,
                        "x": float(point.x),
                        "y": float(point.y),
                        "is_correct": point.is_correct,
                        "point_label": point.point_label,
                        "created_by": point.created_by or payload.created_by,
                        "last_edited_by": point.last_edited_by or payload.last_edited_by,
                        "created_at": now_utc
                    })

                points_insert = supabase.table("pre_shsat_graph_selector_points").insert(point_rows).execute()
                
                if not points_insert.data:
                    # Clean up the question if points insertion fails
                    supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
                    raise HTTPException(status_code=500, detail="Failed to create graph selector points")

            # Return the complete question with points
            return await GraphSelectorService.get_question_details(question_id)

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to create graph selector question: {str(e)}")

    @staticmethod
    async def get_question_details(question_id: int) -> GraphSelectorQuestionOut:
        """Get complete graph selector question details with points"""
        try:
            # Get the main question
            q_response = supabase.table("pre_shsat_questions_clone").select("*").eq("id", question_id).single().execute()
            
            if not q_response.data:
                raise HTTPException(status_code=404, detail="Graph selector question not found")

            question_data = q_response.data

            # Get the points
            points_response = supabase.table("pre_shsat_graph_selector_points").select("*").eq("question_id", question_id).order("created_at").execute()
            
            points = [GraphSelectorPointOut(**point) for point in points_response.data] if points_response.data else []

            # Build the response
            return GraphSelectorQuestionOut(
                id=question_data["id"],
                question=question_data["question"],
                x_min=question_data["x_min"],
                x_max=question_data["x_max"],
                y_min=question_data["y_min"],
                y_max=question_data["y_max"],
                max_selectable_points=question_data["max_selectable_points"],
                graph_instruction=question_data["graph_instruction"],
                graph_type=question_data["graph_type"],
                show_axes=question_data["show_axes"],
                show_labels=question_data["show_labels"],
                snap_to_grid=question_data["snap_to_grid"],
                grid_interval=question_data.get("grid_interval"),
                x_axis_label=question_data.get("x_axis_label"),
                y_axis_label=question_data.get("y_axis_label"),
                points=points,
                explanation=question_data["explanation"],
                created_by=question_data["created_by"],
                last_edited_by=question_data["last_edited_by"],
                created_at=question_data["created_at"],
                updated_at=question_data["updated_at"],
                topic_title=question_data.get("topic_title"),
                sub_topic_title=question_data.get("sub_topic_title")
            )

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to get graph selector question: {str(e)}")

    @staticmethod
    async def update_question(question_id: int, payload: GraphSelectorQuestionUpdate) -> GraphSelectorQuestionOut:
        """Update an existing graph selector question and its points"""
        try:
            now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()

            # Update the main question
            question_data = {
                "question": payload.question,
                "x_min": payload.x_min,
                "x_max": payload.x_max,
                "y_min": payload.y_min,
                "y_max": payload.y_max,
                "max_selectable_points": payload.max_selectable_points,
                "graph_instruction": payload.graph_instruction,
                "graph_type": payload.graph_type,
                "show_axes": payload.show_axes,
                "show_labels": payload.show_labels,
                "snap_to_grid": payload.snap_to_grid,
                "grid_interval": payload.grid_interval,
                "x_axis_label": payload.x_axis_label,
                "y_axis_label": payload.y_axis_label,
                "explanation": payload.explanation,
                "last_edited_by": payload.last_edited_by,
                "updated_at": now_utc
            }

            q_update = supabase.table("pre_shsat_questions_clone").update(question_data).eq("id", question_id).execute()
            
            if not q_update.data:
                raise HTTPException(status_code=404, detail="Graph selector question not found for update")

            # Delete existing points
            supabase.table("pre_shsat_graph_selector_points").delete().eq("question_id", question_id).execute()

            # Insert new points
            if payload.points:
                point_rows = []
                for point in payload.points:
                    point_rows.append({
                        "question_id": question_id,
                        "x": float(point.x),
                        "y": float(point.y),
                        "is_correct": point.is_correct,
                        "point_label": point.point_label,
                        "created_by": point.created_by or payload.last_edited_by,
                        "last_edited_by": point.last_edited_by or payload.last_edited_by,
                        "created_at": now_utc
                    })

                supabase.table("pre_shsat_graph_selector_points").insert(point_rows).execute()

            # Return the updated question with points
            return await GraphSelectorService.get_question_details(question_id)

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to update graph selector question: {str(e)}")

    @staticmethod
    async def delete_question(question_id: int) -> dict:
        """Delete a graph selector question and its points"""
        try:
            # Check if question exists
            q_check = supabase.table("pre_shsat_questions_clone").select("id").eq("id", question_id).single().execute()
            
            if not q_check.data:
                raise HTTPException(status_code=404, detail="Graph selector question not found")

            # Delete points first (foreign key constraint)
            supabase.table("pre_shsat_graph_selector_points").delete().eq("question_id", question_id).execute()

            # Delete the main question
            q_delete = supabase.table("pre_shsat_questions_clone").delete().eq("id", question_id).execute()
            
            if not q_delete.data:
                raise HTTPException(status_code=500, detail="Failed to delete graph selector question")

            return {"status": "success", "message": f"Graph selector question {question_id} deleted successfully"}

        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to delete graph selector question: {str(e)}")

 