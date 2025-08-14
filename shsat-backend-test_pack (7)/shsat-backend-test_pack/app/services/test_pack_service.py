from typing import List, Optional
from app.db.database import get_supabase_client
from app.models.schemas import TestPackQuestionResponse, ShsatTestResponse, CloneTestResponse
import uuid
from datetime import datetime

class TestPackService:
    def __init__(self):
        self.supabase = get_supabase_client()
        # Set the schema for all queries
        self.supabase.postgrest.schema("dev")

    def get_all_tests(self) -> List[ShsatTestResponse]:
        """Get all SHSAT tests."""
        try:
            response = self.supabase.table("shsat_tests").select("*").order("id").execute()
            return [ShsatTestResponse(**test) for test in response.data]
        except Exception as e:
            raise Exception(f"Error getting all tests: {str(e)}")

    def get_test_by_id(self, test_id: int) -> Optional[ShsatTestResponse]:
        """Get a SHSAT test by its ID."""
        try:
            response = self.supabase.table("shsat_tests").select("*").eq("id", test_id).single().execute()
            if response.data:
                return ShsatTestResponse(**response.data)
            return None
        except Exception as e:
            raise Exception(f"Error getting test: {str(e)}")

    def get_test_questions(self, test_id: int) -> List[TestPackQuestionResponse]:
        """Get all questions for a specific test with question type information."""
        try:
            # First check if the test exists
            test = self.get_test_by_id(test_id)
            if not test:
                raise Exception("Test not found")

            # Get all questions for this test
            questions_response = self.supabase.table("test_pack_questions") \
                .select("*") \
                .eq("test_id", test_id) \
                .order("question_order", desc=False) \
                .execute()

            if not questions_response.data:
                return []

            # Get all question types to create a lookup map
            question_types_response = self.supabase.table("test_pack_question_type") \
                .select("id, acronym, name") \
                .execute()

            # Create a lookup map for question types
            question_type_map = {}
            if question_types_response.data:
                for qt in question_types_response.data:
                    question_type_map[qt['id']] = {
                        'acronym': qt['acronym'],
                        'name': qt['name']
                    }

            # Transform the response to include question type acronym
            questions = []
            for question_data in questions_response.data:
                # Add question_type_acronym to the question data
                question_type_id = question_data.get('question_type')
                if question_type_id and question_type_id in question_type_map:
                    question_data['question_type_acronym'] = question_type_map[question_type_id]['acronym']
                    question_data['question_type_name'] = question_type_map[question_type_id]['name']
                else:
                    question_data['question_type_acronym'] = 'MC'  # Default fallback
                    question_data['question_type_name'] = 'Multiple Choice'  # Default fallback
                
                questions.append(TestPackQuestionResponse(**question_data))

            return questions
        except Exception as e:
            raise Exception(f"Error getting test questions: {str(e)}")

    def clone_test(self, source_test_id: int) -> CloneTestResponse:
        """Deeply clone a test, all its questions, passages, and all related tables."""
        try:
            # 1. Verify source test exists
            source_test = self.get_test_by_id(source_test_id)
            if not source_test:
                raise Exception("Source test not found")

            # 2. Get new test_id
            max_id_response = self.supabase.table("shsat_tests") \
                .select("id") \
                .order("id", desc=True) \
                .limit(1) \
                .execute()
            new_test_id = 1
            if max_id_response.data:
                new_test_id = max_id_response.data[0]["id"] + 1

            print(f"new test id is {new_test_id}")

            # 3. Create new test
            new_test_name = f"Test {new_test_id}"
            new_test_data = {
                "id": new_test_id,
                "name": new_test_name,
                "test_description": f"Cloned from {source_test.name}",
                "default_test_text": source_test.default_test_text,
                "root_test_id": source_test_id,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
            }
            self.supabase.table("shsat_tests").insert(new_test_data).execute()

            # 4. Get all questions from the source test
            source_questions = self.supabase.table("test_pack_questions").select("*").eq("test_id", source_test_id).execute().data or []
            if not source_questions:
                return CloneTestResponse(
                    new_test_id=new_test_id,
                    test_name=new_test_name,
                    questions_copied=0,
                    message="Test created successfully, but no questions were found to copy.",
                    questions=[],
                )

            # 5. Clone passages (if any)
            passage_id_map = {}
            passage_ids = [q["passage_id"] for q in source_questions if q.get("passage_id")]
            if passage_ids:
                # Fetch all passages in one call
                passages_resp = self.supabase.table("test_pack_passages").select("*").in_("id", passage_ids).execute()
                passages = passages_resp.data or []
                # Get the current max id once
                max_pid_resp = self.supabase.table("test_pack_passages").select("id").order("id", desc=True).limit(1).execute()
                next_pid = max_pid_resp.data[0]["id"] + 1 if max_pid_resp.data else 1

                list_of_passage_data = []

                for passage in passages:
                    old_pid = passage["id"]
                    new_pid = next_pid
                    next_pid += 1
                    passage_data = passage.copy()
                    passage_data["id"] = new_pid
                    passage_data["created_at"] = datetime.now().isoformat()
                    passage_data["updated_at"] = datetime.now().isoformat()
                    passage_data["created_by"] = None
                    passage_data["last_edited_by"] = None
                    passage_id_map[old_pid] = new_pid

                    list_of_passage_data.append(passage_data)

                if len(list_of_passage_data) > 0:
                    self.supabase.table("test_pack_passages").insert(list_of_passage_data).execute()

            # 6. Prepare to clone questions and all related tables
            max_qid_resp = self.supabase.table("test_pack_questions").select("question_id").order("question_id", desc=True).limit(1).execute()
            next_qid = 1
            if max_qid_resp.data:
                next_qid = max_qid_resp.data[0]["question_id"] + 1
            question_id_map = {}
            cloned_questions = []
            for q in source_questions:
                del q["id"]
                old_qid = q["question_id"]
                new_qid = next_qid
                next_qid += 1
                question_id_map[old_qid] = new_qid
                q_data = q.copy()
                q_data["question_id"] = new_qid
                q_data["test_id"] = new_test_id
                if q_data.get("passage_id") in passage_id_map:
                    q_data["passage_id"] = passage_id_map[q_data["passage_id"]]
                q_data["created_at"] = datetime.now().isoformat()
                q_data["updated_at"] = datetime.now().isoformat()
                q_data["created_by"] = None
                q_data["last_edited_by"] = None
                # Do NOT set is_active; preserve the original value
                cloned_questions.append(q_data)
                
            if cloned_questions:
                self.supabase.table("test_pack_questions").insert(cloned_questions).execute()

            # 7. Clone all related tables for each question
            # Helper: get new id for serial tables
            def get_next_id(table, id_col="id"):
                resp = self.supabase.table(table).select(id_col).order(id_col, desc=True).limit(1).execute()
                if resp.data:
                    return resp.data[0][id_col] + 1
                return 1

            # a. test_pack_answer_choices
            # Collect all old_qids to fetch all choices in one query
            old_qids = list(question_id_map.keys())
            if old_qids:
                # Fetch all choices for all old_qids in one call
                all_choices_resp = self.supabase.table("test_pack_answer_choices").select("*").in_("question_id", old_qids).execute()
                all_choices = all_choices_resp.data or []
                # Group choices by old_qid
                choices_by_qid = {}
                for c in all_choices:
                    choices_by_qid.setdefault(c["question_id"], []).append(c)
                # Prepare all new choices for bulk insert
                new_choices = []
                for old_qid, new_qid in question_id_map.items():
                    for c in choices_by_qid.get(old_qid, []):
                        c_data = c.copy()
                        c_data["id"] = str(uuid.uuid4())
                        c_data["question_id"] = new_qid
                        c_data["created_by"] = None
                        c_data["last_edited_by"] = None
                        c_data["updated_at"] = datetime.now().isoformat()
                        new_choices.append(c_data)
                if new_choices:
                    self.supabase.table("test_pack_answer_choices").insert(new_choices).execute()

            # b. test_pack_table_grid_answers (optimized: fetch and insert in bulk)
            # Gather all old_qids to fetch all answers in one query
            old_qids = list(question_id_map.keys())
            if old_qids:
                all_answers_resp = self.supabase.table("test_pack_table_grid_answers").select("*").in_("question_id", old_qids).execute()
                all_answers = all_answers_resp.data or []
                # Group answers by old_qid
                answers_by_qid = {}
                for a in all_answers:
                    answers_by_qid.setdefault(a["question_id"], []).append(a)
                # Prepare all new answers for bulk insert
                new_answers = []
                next_id = get_next_id("test_pack_table_grid_answers")
                for old_qid, new_qid in question_id_map.items():
                    for a in answers_by_qid.get(old_qid, []):
                        a_data = a.copy()
                        a_data["id"] = next_id
                        next_id += 1
                        a_data["question_id"] = new_qid
                        a_data["created_by"] = None
                        a_data["last_edited_by"] = None
                        a_data["created_at"] = datetime.now().isoformat()
                        a_data["updated_at"] = datetime.now().isoformat()
                        new_answers.append(a_data)
                if new_answers:
                    self.supabase.table("test_pack_table_grid_answers").insert(new_answers).execute()

            # c. test_pack_hot_text_regions (optimized: fetch and insert in bulk)
            old_qids = list(question_id_map.keys())
            if old_qids:
                # Fetch all regions for all old_qids in one call
                all_regions_resp = self.supabase.table("test_pack_hot_text_regions").select("*").in_("question_id", old_qids).execute()
                all_regions = all_regions_resp.data or []
                # Group regions by old_qid
                regions_by_qid = {}
                for r in all_regions:
                    regions_by_qid.setdefault(r["question_id"], []).append(r)
                # Prepare all new regions for bulk insert
                new_regions = []
                next_id = get_next_id("test_pack_hot_text_regions")
                for old_qid, new_qid in question_id_map.items():
                    for r in regions_by_qid.get(old_qid, []):
                        r_data = r.copy()
                        r_data["id"] = next_id
                        next_id += 1
                        r_data["question_id"] = new_qid
                        r_data["created_at"] = datetime.now().isoformat()
                        r_data["updated_at"] = datetime.now().isoformat()
                        new_regions.append(r_data)
                if new_regions:
                    self.supabase.table("test_pack_hot_text_regions").insert(new_regions).execute()

            # d. test_pack_graph_selector_points (optimized: fetch and insert in bulk)
            old_qids = list(question_id_map.keys())
            if old_qids:
                all_points_resp = self.supabase.table("test_pack_graph_selector_points").select("*").in_("question_id", old_qids).execute()
                all_points = all_points_resp.data or []
                # Group points by old_qid
                points_by_qid = {}
                for p in all_points:
                    points_by_qid.setdefault(p["question_id"], []).append(p)
                # Prepare all new points for bulk insert
                new_points = []
                next_id = get_next_id("test_pack_graph_selector_points")
                for old_qid, new_qid in question_id_map.items():
                    for p in points_by_qid.get(old_qid, []):
                        p_data = p.copy()
                        p_data["id"] = next_id
                        next_id += 1
                        p_data["question_id"] = new_qid
                        p_data["created_by"] = None
                        p_data["last_edited_by"] = None
                        p_data["created_at"] = datetime.now().isoformat()
                        p_data["updated_at"] = datetime.now().isoformat()
                        new_points.append(p_data)
                if new_points:
                    self.supabase.table("test_pack_graph_selector_points").insert(new_points).execute()

            # e. test_pack_dnd_choices and f. test_pack_dnd_buckets (bulk fetch and insert to reduce DB calls)
            dnd_choice_id_map = {}
            dnd_bucket_id_map = {}

            old_qids = list(question_id_map.keys())
            # Bulk fetch all DND choices and buckets for all old_qids
            all_choices_resp = self.supabase.table("test_pack_dnd_choices").select("*").in_("question_id", old_qids).execute()
            all_buckets_resp = self.supabase.table("test_pack_dnd_buckets").select("*").in_("question_id", old_qids).execute()
            all_choices = all_choices_resp.data or []
            all_buckets = all_buckets_resp.data or []

            # Group by old_qid
            choices_by_qid = {}
            for c in all_choices:
                choices_by_qid.setdefault(c["question_id"], []).append(c)
            buckets_by_qid = {}
            for b in all_buckets:
                buckets_by_qid.setdefault(b["question_id"], []).append(b)

            # Prepare all new choices and buckets for bulk insert
            new_choices = []
            new_buckets = []
            next_choice_id = get_next_id("test_pack_dnd_choices")
            next_bucket_id = get_next_id("test_pack_dnd_buckets")

            for old_qid, new_qid in question_id_map.items():
                # Choices
                for c in choices_by_qid.get(old_qid, []):
                    old_cid = c["id"]
                    c_data = c.copy()
                    c_data["id"] = next_choice_id
                    dnd_choice_id_map[old_cid] = next_choice_id
                    next_choice_id += 1
                    c_data["question_id"] = new_qid
                    c_data["created_by"] = None
                    c_data["last_edited_by"] = None
                    c_data["created_at"] = datetime.now().isoformat()
                    c_data["updated_at"] = datetime.now().isoformat()
                    new_choices.append(c_data)
                # Buckets
                for b in buckets_by_qid.get(old_qid, []):
                    old_bid = b["id"]
                    b_data = b.copy()
                    b_data["id"] = next_bucket_id
                    dnd_bucket_id_map[old_bid] = next_bucket_id
                    next_bucket_id += 1
                    b_data["question_id"] = new_qid
                    b_data["created_by"] = None
                    b_data["last_edited_by"] = None
                    b_data["created_at"] = datetime.now().isoformat()
                    b_data["updated_at"] = datetime.now().isoformat()
                    new_buckets.append(b_data)

            if new_choices:
                self.supabase.table("test_pack_dnd_choices").insert(new_choices).execute()
            if new_buckets:
                self.supabase.table("test_pack_dnd_buckets").insert(new_buckets).execute()

            # g. test_pack_dnd_assignments (optimized: fetch and insert in bulk)
            old_qids = list(question_id_map.keys())
            if old_qids:
                # Fetch all assignments for all old_qids in one call
                all_assignments_resp = self.supabase.table("test_pack_dnd_assignments").select("*").in_("question_id", old_qids).execute()
                all_assignments = all_assignments_resp.data or []
                # Group assignments by old_qid
                assignments_by_qid = {}
                for a in all_assignments:
                    assignments_by_qid.setdefault(a["question_id"], []).append(a)
                # Prepare all new assignments for bulk insert
                new_assignments = []
                next_id = get_next_id("test_pack_dnd_assignments")
                for old_qid, new_qid in question_id_map.items():
                    for a in assignments_by_qid.get(old_qid, []):
                        a_data = a.copy()
                        a_data["id"] = next_id
                        next_id += 1
                        a_data["question_id"] = new_qid
                        # Update choice_id and bucket_id using the maps
                        if a_data.get("choice_id") in dnd_choice_id_map:
                            a_data["choice_id"] = dnd_choice_id_map[a_data["choice_id"]]
                        if a_data.get("bucket_id") in dnd_bucket_id_map:
                            a_data["bucket_id"] = dnd_bucket_id_map[a_data["bucket_id"]]
                        a_data["created_by"] = None
                        a_data["last_edited_by"] = None
                        a_data["created_at"] = datetime.now().isoformat()
                        a_data["updated_at"] = datetime.now().isoformat()
                        new_assignments.append(a_data)
                if new_assignments:
                    self.supabase.table("test_pack_dnd_assignments").insert(new_assignments).execute()

            # 8. Build response: fetch all questions with related data for the new test
            questions_with_related = self.get_test_questions_paginated(new_test_id, 1, 1000)["questions"]
            return CloneTestResponse(
                new_test_id=new_test_id,
                test_name=new_test_name,
                questions_copied=len(cloned_questions),
                message=f"Test cloned successfully. Created '{new_test_name}' with {len(cloned_questions)} questions.",
                questions=questions_with_related,
            )
        except Exception as e:
            raise Exception(f"Error cloning test: {str(e)}")

    def toggle_question_active(self, question_id: int, test_id: int, is_active: bool) -> TestPackQuestionResponse:
        """Toggle a question's active status."""
        try:
            # First check if the question exists
            question_response = self.supabase.table("test_pack_questions") \
                .select("*") \
                .eq("question_id", question_id) \
                .execute()

            if not question_response.data or len(question_response.data) == 0:
                raise Exception("Question not found")

            question = question_response.data[0]

            # If trying to activate, check the active questions count
            if is_active:
                active_count_response = self.supabase.table("test_pack_questions") \
                    .select("question_id", count="exact") \
                    .eq("test_id", test_id) \
                    .eq("is_active", True) \
                    .execute()

                if active_count_response.count and active_count_response.count >= 114:
                    raise Exception("Maximum active questions (114) already reached for this test")

            # Update the question's active status
            update_response = self.supabase.table("test_pack_questions") \
                .update({"is_active": is_active}) \
                .eq("question_id", question_id) \
                .execute()

            if not update_response.data or len(update_response.data) == 0:
                raise Exception("Failed to update question status")

            return TestPackQuestionResponse(**update_response.data[0])
        except Exception as e:
            raise Exception(f"Error toggling question active status: {str(e)}")

    # Mapping from frontend/backend acronyms to DB acronyms/IDs
    QUESTION_TYPE_MAP = {
        'REA': 36, 'REB': 37, 'RC': 38, 'GI': 39, 'MC': 40, 'TF': 41, 'BLANK': 42, 'BLNK': 42,
        'RESP': 43, 'MA': 44, 'HTTX': 45, 'HOT_TEXT': 45, 'DND': 46, 'TABLE_GRID': 47, 'TBGD': 47, 'RS': 48,
    }

    def create_test_pack_question(self, question_data: dict) -> TestPackQuestionResponse:
        """Create a new question in the test_pack_questions table, auto-generating question_id, and insert choices into test_pack_answer_choices."""
        try:
            # Extract choices from payload (if present)
            choices = question_data.pop('choices', None)

            # Map question_type acronym or string to DB id if needed
            qtype = question_data.get('question_type')
            if isinstance(qtype, str):
                mapped = self.QUESTION_TYPE_MAP.get(qtype.upper())
                if mapped:
                    question_data['question_type'] = mapped

            # Ensure difficulty is a number if present
            if 'difficulty' in question_data:
                try:
                    question_data['difficulty'] = int(question_data['difficulty'])
                except Exception:
                    question_data['difficulty'] = None

            # Generate a unique question_id
            max_id_response = self.supabase.table("test_pack_questions") \
                .select("question_id") \
                .order("question_id", desc=True) \
                .limit(1) \
                .execute()
            next_question_id = 1
            if max_id_response.data and len(max_id_response.data) > 0:
                next_question_id = max_id_response.data[0]["question_id"] + 1
            question_data["question_id"] = next_question_id

            # Generate sequential question_number for this test
            test_id = question_data.get("test_id")
            if test_id:
                max_question_number_response = self.supabase.table("test_pack_questions") \
                    .select("question_number") \
                    .eq("test_id", test_id) \
                    .order("question_number", desc=True) \
                    .limit(1) \
                    .execute()
                next_question_number = 1
                if max_question_number_response.data and len(max_question_number_response.data) > 0:
                    max_question_number = max_question_number_response.data[0]["question_number"]
                    if max_question_number is not None:
                        next_question_number = max_question_number + 1
                question_data["question_number"] = next_question_number

            # Ensure created_by and last_edited_by are set if not provided
            if 'created_by' not in question_data or not question_data['created_by']:
                question_data['created_by'] = question_data.get('last_edited_by', 'system')
            if 'last_edited_by' not in question_data or not question_data['last_edited_by']:
                question_data['last_edited_by'] = question_data.get('created_by', 'system')

            # Insert the question
            response = self.supabase.table("test_pack_questions").insert(question_data).execute()
            if not response.data or len(response.data) == 0:
                raise Exception("Failed to create question")
            question = response.data[0]

            # Insert choices if present
            if choices and isinstance(choices, list):
                for idx, choice in enumerate(choices):
                    # Ensure is_correct is boolean
                    is_correct = choice.get("is_correct", False)
                    if isinstance(is_correct, str):
                        is_correct = is_correct.lower() == 'true'
                    choice_data = {
                        "id": str(uuid.uuid4()),
                        "question_id": next_question_id,
                        "display_order": idx,
                        "answer_text": choice.get("choice_text"),
                        "is_correct": is_correct,
                        "choice_label": choice.get("choice_label"),
                        "answer_explanation": choice.get("explanation"),
                        "choice_image_url": choice.get("choice_image_url"),
                        "created_by": question_data.get("created_by", "system"),
                        "last_edited_by": question_data.get("last_edited_by", "system"),
                    }
                    self.supabase.table("test_pack_answer_choices").insert(choice_data).execute()

            return TestPackQuestionResponse(**question)
        except Exception as e:
            raise Exception(f"Error creating test pack question: {str(e)}")

    def get_test_questions_paginated(self, test_id: int, page: int, per_page: int):
        offset = (page - 1) * per_page
        # Get total count for pagination
        total_resp = self.supabase.table("test_pack_questions") \
            .select("question_id", count="exact") \
            .eq("test_id", test_id) \
            .execute()
        total = total_resp.count or 0

        # Fetch questions for this page, ordered by question_number
        questions_resp = self.supabase.table("test_pack_questions") \
            .select("*") \
            .eq("test_id", test_id) \
            .order("question_number") \
            .range(offset, offset + per_page - 1) \
            .execute()
        questions = questions_resp.data or []

        for q in questions:
            qid = q["question_id"]
            # Get question type acronym and name
            qt_acronym = None
            qt_name = None
            if q.get("question_type"):
                qt_resp = self.supabase.table("test_pack_question_type").select("acronym, name").eq("id", q["question_type"]).single().execute()
                if qt_resp.data:
                    qt_acronym = qt_resp.data["acronym"]
                    qt_name = qt_resp.data["name"]
                    q["question_type_acronym"] = qt_acronym
                    q["question_type_name"] = qt_name
            # Always fetch choices for all question types
            q["choices"] = self.supabase.table("test_pack_answer_choices").select("*").eq("question_id", qid).order("display_order").execute().data or []
            # TABLE_GRID
            if qt_acronym == "TABLE_GRID":
                q["table_grid_answers"] = self.supabase.table("test_pack_table_grid_answers").select("*").eq("question_id", qid).execute().data or []
            # HOT_TEXT
            if qt_acronym == "HOT_TEXT":
                q["hot_text_regions"] = self.supabase.table("test_pack_hot_text_regions").select("*").eq("question_id", qid).order("start_idx").execute().data or []
            # GRAPH_SELECTOR
            if qt_acronym == "GRAPH_SELECTOR":
                q["graph_selector_points"] = self.supabase.table("test_pack_graph_selector_points").select("*").eq("question_id", qid).execute().data or []
            # DND
            if qt_acronym == "DND":
                q["dnd_choices"] = self.supabase.table("test_pack_dnd_choices").select("*").eq("question_id", qid).order("choice_order").execute().data or []
                q["dnd_buckets"] = self.supabase.table("test_pack_dnd_buckets").select("*").eq("question_id", qid).order("bucket_order").execute().data or []
                q["dnd_assignments"] = self.supabase.table("test_pack_dnd_assignments").select("*").eq("question_id", qid).execute().data or []
            # Passage
            if q.get("passage_id"):
                passage_resp = self.supabase.table("test_pack_passages").select("*").eq("id", q["passage_id"]).single().execute()
                q["passage"] = passage_resp.data if passage_resp.data else None

        return {
            "total": total,
            "questions": questions,
            "page": page,
            "per_page": per_page
        } 