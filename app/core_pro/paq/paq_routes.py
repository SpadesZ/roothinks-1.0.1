# Roothinks source maintenance contract
# 檔案路徑: app/core_pro/paq/paq_routes.py
# 模組定位: PAQ 核心層；管理研究題目、分類矩陣與 provisional/formal 專案銜接。
# 主要責任: 提供 PAQ 狀態、taxonomy、LLM 分析與 provisional-to-formal promotion API，並在每個入口驗證專案權限。
# 上下游: Dashboard/PAQ 頁面 -> PAQ routes/core -> Project 與 data/<pid>/literature/paq_records。
# 維護邊界: 設定與共享狀態只能在既定初始化邊界改動；錯誤不得以表面成功掩蓋資料或授權不完整。
# 驗證: python -m pytest test/unit tests -q
#路徑(./app/core_pro/paq/paq_routes.py) #版本 v2.10（Fix 8 r3e M1：分類軸不完整不能轉正，回 400 並列出缺什麼）v2.9（r3b M1：正式研究可用固定分類軸補生成一次立方體；v2.8 r3a M4：立方體失敗依原因回白話訊息、轉正回傳 formal_pid）#更版時間 20261219
# v2.7（Round 3 U6）：task_1paqswot 支援 input_data.preview=true —— 只回傳 AI 結果，不寫 PaqSurvey、
#   不寫 taxonomy_v1.json。前端「全新生成」先顯示新舊對照，使用者按「採用」才經 /save_taxonomy 存檔；
#   「捨棄」時使用者原本的修改完全沒被動過。
from flask import Blueprint, request, jsonify, current_app
from app import db
from app.models import Project, PaqSurvey, MetadataIndex
from app.core_pro.paq.paq_core import PaqCore
from app.core_pro.paq.promote_readiness import promote_missing_items, PROMOTE_INCOMPLETE_MESSAGE
# [v1.8 Fix] 安全引入 PaqMatrix (避免 ImportError 導致整個 Blueprint 崩潰)
try:
    from app.core_pro.paq.paq_matrix import PaqMatrix
    HAS_PAQ_MATRIX = True
except ImportError:
    HAS_PAQ_MATRIX = False
    logger.warning("[PAQ Routes] Warning: paq_matrix not found, cube returns raw voxels.")
from app.llm_service.matching_tasks import task_1paqswot, task_2cubegen, task2A_paqchat
# [v1.8 Fix] promote 需要 IndexService
from app.services.index_service import IndexService
from app.services.formal_project_sync import ensure_formal_project_records, resolve_data_root
import json
import ast
import os
import shutil
import glob
import logging
from werkzeug.exceptions import BadRequest, Forbidden, Unauthorized
from app.security import validate_id, enforce_project_ownership, describe_project_access, current_user_review_scoped

bp = Blueprint('paq', __name__, url_prefix='/api/paq')
logger = logging.getLogger("PaqRoutes")


def _safe_pid(raw_pid: str) -> str:
    p = validate_id(raw_pid, "project_id")
    enforce_project_ownership(p)
    return p


def _current_actor() -> str:
    """
    誰在跟 PAQ Co-Pilot 對話。寫進 chat record 的 `actor` 欄。

    與 `literature_routes.current_screening_actor()` 同語意（刻意不跨 core_pro
    模組 import，那會讓 PAQ 依賴 Literature）：非 session 模式記成 `local:<AUTH_MODE>`，
    讓稽核一眼看出這筆不是線上使用者留下的，而不是假裝成某個真實帳號。
    """
    try:
        from flask_login import current_user

        if getattr(current_user, "is_authenticated", False):
            return (
                str(getattr(current_user, "email", "") or "").strip()
                or f"user:{getattr(current_user, 'id', '')}"
            )
    except Exception:
        pass

    return f"local:{os.environ.get('AUTH_MODE', 'unknown')}"

#V2.3修改起點 ===========================================================================
@bp.route('/status/<pid>', methods=['GET'])
def get_paq_status(pid):
    """ 取得 PAQ 專案狀態與基本資訊 """
    try:
        pid = _safe_pid(pid)
        project = Project.query.filter_by(project_id=pid).first()
        if not project:
            return jsonify({'success': False, 'message': 'Project not found'}), 404

        survey = PaqSurvey.query.filter_by(project_ref_id=project.id).first()
        
        pi_name = "Unknown"
        members_data = project.members
        
        # 1. 資料清洗與型別轉換
        if members_data:
            if isinstance(members_data, str):
                try:
                    members_data = json.loads(members_data)
                except json.JSONDecodeError:
                    try:
                        members_data = ast.literal_eval(members_data)
                    except Exception:
                        members_data = []

        # 2. 搜尋 PI 並執行【後端強制英文全名萃取】
        if isinstance(members_data, list):
            for m in members_data:
                if isinstance(m, dict):
                    role = m.get('role', '')
                
                    # 1. 精準比對PI 角色
                    if role.startswith('主持人') or (('PI' in role or '主持人' in role) and 'Co-PI' not in role and '共同' not in role):
                        raw_name = m.get('name', 'Unknown')
                                
                        if isinstance(raw_name, dict):
                            # [v1.9 核心邏輯] 優先處理三層嵌套的英文節點 (English First)
                            en_node = raw_name.get('en') or raw_name.get('english') or raw_name.get('English')
                        
                            # 2. 優先萃取英文姓名
                            if isinstance(en_node, dict):
                                given = en_node.get('given') or en_node.get('first') or ''
                                surname = en_node.get('surname') or en_node.get('last') or en_node.get('family') or ''
                                if given or surname:
                                    pi_name = f"{surname} {given}".strip()
                        
                            elif isinstance(en_node, str) and en_node.strip():
                                pi_name = en_node.strip()
                                    
                            # 3. 若無英文，退而求其次抓中文
                            if pi_name == 'Unknown' or not isinstance(pi_name, str):
                                orig_node = raw_name.get('original') or raw_name.get('zh') or raw_name.get('native')
                                if isinstance(orig_node, dict):
                                    surname = orig_node.get('surname') or orig_node.get('last') or ''
                                    given = orig_node.get('given') or orig_node.get('first') or ''
                                    if surname or given:
                                        pi_name = f"{surname}{given}".strip()

                        elif isinstance(raw_name, str) and raw_name.strip():
                            pi_name = raw_name.strip()
                        
                        break
                          
        response_data = {
            'success': True,
            'project_id': project.project_id,  
            'name': project.name,              
            'pi_name': pi_name,               
            'status': project.status,
            'research_title': project.research_title,
            # NOTE(NOTE-027): 前端據此決定 #chat-input 等元素的呈現。
            # can_edit 由 describe_project_access 直接問 enforcement 函式算出，
            # 前端不得自行由 role 推導 —— 那會生出第二份角色表。
            'access': describe_project_access(pid),
            'members': members_data if isinstance(members_data, list) else [],
            'survey': {
                'axis_labels': survey.axis_labels if survey else {},
                'axis_tags': survey.axis_tags if survey else {},
                'cube_data': survey.cube_data if survey else None
            }
        }
        return jsonify(response_data), 200

    except Exception as e:
        if isinstance(e, BadRequest):
            return jsonify({'success': False, 'message': 'Invalid request'}), 400
        if isinstance(e, Forbidden):
            return jsonify({'success': False, 'message': 'Forbidden'}), 403
        if isinstance(e, Unauthorized):
            return jsonify({'success': False, 'message': 'Unauthorized'}), 401
        logger.error("[PAQ Status Error] %s", e, exc_info=True)
        return jsonify({'success': False, 'message': 'Internal server error'}), 500

@bp.route('/save_taxonomy', methods=['POST'])
def save_taxonomy():
    """ 專屬手動存檔通道 """
    try:
        data = request.get_json()
        pid = _safe_pid(data.get('pid'))
        labels = data.get('labels', {})
        tags = data.get('tags', {})

        project = Project.query.filter_by(project_id=pid).first()
        if not project:
            return jsonify({'success': False, 'message': 'Project not found'}), 404

        # [v2.6 Security] 阻擋唯讀專案的修改
        if project.status == 'readonly':
            return jsonify({'success': False, 'message': 'Project is locked (Read-Only).'}), 403

        taxonomy_data = {
            'axis_labels': labels,
            'axis_tags': tags
        }

        PaqCore._update_survey_data(project.id, taxonomy=taxonomy_data)
        # [Path Convergence] 新檔案寫入單層 data/<pid>/paq/，並同步舊層路徑副本維持相容。
        PaqCore._save_json(pid, '', 'taxonomy_manual_update.json', taxonomy_data)
        PaqCore._save_json(pid, 'paq', 'taxonomy_manual_update.json', taxonomy_data)

        return jsonify({'success': True, 'message': 'Manual taxonomy saved successfully.'}), 200

    except Exception as e:
        if isinstance(e, BadRequest):
            return jsonify({'success': False, 'message': 'Invalid request'}), 400
        if isinstance(e, Forbidden):
            return jsonify({'success': False, 'message': 'Forbidden'}), 403
        if isinstance(e, Unauthorized):
            return jsonify({'success': False, 'message': 'Unauthorized'}), 401
        logger.error("[Save Taxonomy Error] %s", e, exc_info=True)
        return jsonify({'success': False, 'message': "Internal server error"}), 500

@bp.route('/chat_history/<pid>', methods=['GET'])
def get_paq_chat_history(pid):
    """
    讀回這個專案的 PAQ 2A 對話紀錄。

    NOTE(NOTE-022): 存檔沒有讀取端就等於沒存 —— 前端的 `chatSessionHistory`
    原本純粹是瀏覽器變數，重新整理就沒了，伺服器上也一筆都沒有。
    這支端點是那一半。

    權限：`_safe_pid` 會過 `enforce_project_ownership`，GET 的門檻是 viewer；
    coauthor 另由 `app/__init__.py` 的模組守衛擋在 PAQ 之外。
    對話內容屬專案內容，不另設更嚴的門檻。
    """
    try:
        safe_pid = _safe_pid(pid)
        project = Project.query.filter_by(project_id=safe_pid).first()
        if not project:
            return jsonify({'success': False, 'message': 'Project not found'}), 404
        # 教授審閱身分（PA-01）：AI 對話是研究者的私人工作，不在審閱範圍。
        if current_user_review_scoped(safe_pid):
            return jsonify({'success': False, 'review_scope': True,
                            'message': '教授審閱權限不包含研究者的 AI 對話'}), 403

        try:
            limit = int(request.args.get('limit', 40))
        except (TypeError, ValueError):
            limit = 40
        limit = max(1, min(limit, 200))

        records = PaqCore.load_chat_records(safe_pid, limit=limit)
        return jsonify({'success': True, 'data': {'records': records}}), 200

    except Exception as e:
        if isinstance(e, BadRequest):
            return jsonify({'success': False, 'message': 'Invalid request'}), 400
        if isinstance(e, Forbidden):
            return jsonify({'success': False, 'message': 'Forbidden'}), 403
        if isinstance(e, Unauthorized):
            return jsonify({'success': False, 'message': 'Unauthorized'}), 401
        logger.error("[PAQ Chat History Error] %s", e, exc_info=True)
        return jsonify({'success': False, 'message': 'Internal server error'}), 500


@bp.route('/run_task', methods=['POST'])
def run_paq_task():
    """ 執行 PAQ AI 任務 """
    try:
        data = request.get_json(silent=True) or {}
        pid = _safe_pid(data.get('pid'))
        task_id = data.get('task_id')
        input_data = data.get('input_data', {})
        project = Project.query.filter_by(project_id=pid).first()
        if not project:
            return jsonify({'success': False, 'message': 'Project not found'}), 404
            
        # [v2.6 Security] 阻擋唯讀專案執行任何 AI 任務
        if project.status == 'readonly':
            return jsonify({'success': False, 'message': 'Project is locked (Read-Only). AI execution disabled.'}), 403
        
        context = project.to_dict()

        if task_id == 'task_1paqswot':
            mode = input_data.get('mode', 'fresh')
            user_edits = input_data.get('user_edits', {})
            
            success, result = task_1paqswot.execute_paq_taxonomy(context, mode=mode, user_edits=user_edits)
            if success and input_data.get('preview') is True:
                # 預覽：不覆蓋使用者目前的 taxonomy；採用時前端會呼叫 /save_taxonomy。
                return jsonify({'success': True, 'data': result, 'preview': True})
            if success:
                PaqCore._update_survey_data(project.id, taxonomy=result)
                PaqCore._save_json(pid, 'paq', 'taxonomy_v1.json', result)
                return jsonify({'success': True, 'data': result})
            else:
                return jsonify({'success': False, 'message': result}), 500

        elif task_id == 'task_2cubegen':
            taxonomy_context = {
                'axis_labels': input_data.get('labels', {}),
                'axis_tags': input_data.get('tags', {})
            }
            if project.status == 'formal':
                # R3b M1：沒有立方體就轉正的正式研究，要能補生成，否則「定題目」永遠無法完成。
                # 正式研究的分類軸已固定：一律用伺服器存的分類軸，不用瀏覽器送來的；
                # 已經有立方體就不再覆蓋（正式研究的架構定案後不變）。
                survey = PaqSurvey.query.filter_by(project_ref_id=project.id).first()
                if survey is not None and survey.cube_data:
                    return jsonify({'success': False, 'error': 'fixed',
                                    'message': '這個正式研究已經有研究立方體，分類架構已固定，不會重新生成。'}), 409
                taxonomy_context = {
                    'axis_labels': (survey.axis_labels if survey else None) or {},
                    'axis_tags': (survey.axis_tags if survey else None) or {},
                }
            
            success, result = task_2cubegen.execute_cube_gen(context, taxonomy_context)
            if success:
                if HAS_PAQ_MATRIX:
                    matrix_data = PaqMatrix.transform(taxonomy_context, result)
                    view_data = matrix_data.get('view_data', [])
                else:
                    view_data = result.get('voxels', [])
                
                PaqCore._update_survey_data(project.id, cube={'voxels': view_data})
                PaqCore._save_json(pid, 'paq', 'cube_v1.json', result)
                
                return jsonify({'success': True, 'data': {'view_data': view_data}})
            else:
                # Round 3 review a M4：依原因給白話訊息；原始訊息（含模型輸出片段）只進伺服器紀錄。
                code, status, message = _cube_failure(result)
                logger.warning("[PAQ cube] pid=%s failed (%s): %s", pid, code, str(result)[:300])
                return jsonify({'success': False, 'error': code, 'message': message}), status

        elif task_id == 'task_2a_chat':
            user_msg = input_data.get('user_input')
            chat_history = input_data.get('chat_history', [])

            # NOTE(NOTE-022): 這三件事（帶 taxonomy/cube、存檔、註冊索引）原本只寫在
            # PaqCore.run_paq_task 裡，而那個方法**全 repo 沒有任何呼叫端** ——
            # 前端打的一直是本函式。所以 v0.5 的存檔與 v0.6 的 taxonomy 傳遞
            # 從來沒有執行過一次。
            survey = PaqSurvey.query.filter_by(project_ref_id=project.id).first()
            taxonomy_data = {}
            cube_data = []
            if survey:
                taxonomy_data = {
                    'axis_labels': survey.axis_labels or {},
                    'axis_tags': survey.axis_tags or {},
                }
                cube_data = survey.cube_data or []

            success, result = task2A_paqchat.execute_paq_chat(
                context, chat_history, user_msg, taxonomy_data, cube_data
            )

            if success:
                reply_content = result.get('reply') if isinstance(result, dict) else str(result)
                # 持久化失敗不得讓使用者的這一輪對話整個消失（回覆已經產生了），
                # 但也不得靜默：記 error 並在回應裡明示這一輪沒有存下來。
                persisted = True
                try:
                    saved_path = PaqCore._save_chat_record(
                        pid, user_msg, reply_content, actor=_current_actor()
                    )
                    IndexService.register_index(
                        pid=pid,
                        module='paq',
                        folder='paq_chat',
                        path=f"paq/chat/{os.path.basename(saved_path or '')}",
                        content=(user_msg or '')[:200],
                    )
                except Exception as persist_error:
                    persisted = False
                    logger.error(
                        "[PAQ Chat Persist] pid=%s 對話未能存檔: %s",
                        pid, persist_error, exc_info=True,
                    )
                return jsonify({
                    'success': True,
                    'data': {'reply': reply_content, 'persisted': persisted},
                })
            else:
                return jsonify({'success': False, 'message': result}), 500

        else:
            return jsonify({'success': False, 'message': f'Unknown Task ID: {task_id}'}), 400

    except Exception as e:
        if isinstance(e, BadRequest):
            return jsonify({'success': False, 'message': 'Invalid request'}), 400
        if isinstance(e, Forbidden):
            return jsonify({'success': False, 'message': 'Forbidden'}), 403
        if isinstance(e, Unauthorized):
            return jsonify({'success': False, 'message': 'Unauthorized'}), 401
        logger.error("[Run Task Error] %s", e, exc_info=True)
        return jsonify({'success': False, 'message': "Internal server error"}), 500

def _cube_failure(raw):
    """把 task_2cubegen 的失敗字串分類成（代碼, HTTP 狀態, 給使用者的白話訊息）。

    Round 3 review a M4：原本一律 500，前端再說「可能是 AI 運算逾時」——模型回了壞格式時
    這句話是錯的，使用者會一直重試同一件不會成功的事。
    """
    text = str(raw or '')
    if text.startswith('Missing taxonomy'):
        return ('incomplete', 400,
                '三個軸都要至少有一個分類標籤，才能生成研究立方體。請先完成「步驟 1：研究分類軸」。')
    from app.errors import LLM_NOT_CONFIGURED_MESSAGE, is_llm_not_configured
    if is_llm_not_configured(text):   # Fix 7（r3d M2）：沒設定模型，重試不會成功
        return ('not_configured', 503, LLM_NOT_CONFIGURED_MESSAGE)
    if text.startswith('LLM Error'):
        return ('provider', 502,
                'AI 服務這次沒有回應或連不上。請稍後再按一次「生成研究立方體」；一直發生的話，請管理者檢查 AI 連線設定。')
    if text.startswith('Invalid JSON') or text.startswith('JSON Parse Failed'):
        return ('model_format', 502,
                'AI 這次回傳的內容格式不對，沒辦法畫成立方體。請再按一次「生成研究立方體」；一直發生的話，請管理者換一個 AI 模型。')
    return ('internal', 500, '生成研究立方體時發生問題，我們已記錄。請稍後再試。')


@bp.route('/promote', methods=['POST'])
def promote_project():
    try:
        data = request.get_json(silent=True) or {}
        pid = _safe_pid(data.get('pid'))
        final_topic = data.get('final_topic')
        
        project = Project.query.filter_by(project_id=pid).first()
        if not project:
            return jsonify({'success': False, 'message': 'Project not found'}), 404
            
        # [v2.6 Security] 防止已被 promote 過的唯讀專案重複執行
        if project.status == 'readonly':
            return jsonify({'success': False, 'message': 'Project is already promoted.'}), 403
            
        # Fix 8（審查 r3e M1）：轉正會把分類軸固定且不能復原。三個軸都要有名稱、每軸至少一個標籤，
        # 否則「定題目」永遠不會完成。這裡是把關點（前端確認框也會先列出來，但不能只靠前端）。
        survey_now = PaqSurvey.query.filter_by(project_ref_id=project.id).first()
        missing = promote_missing_items(getattr(survey_now, 'axis_labels', None),
                                        getattr(survey_now, 'axis_tags', None))
        if missing:
            return jsonify({'success': False, 'code': 'incomplete',
                            'message': PROMOTE_INCOMPLETE_MESSAGE, 'missing': missing}), 400

        new_pid = f"{pid}-p"
        
        existing_p = Project.query.filter_by(project_id=new_pid).first()
        if existing_p:
            return jsonify({'success': False, 'message': 'Promoted project already exists.'}), 400

        resolved_title = (
            (final_topic or '').strip()
            or (project.name or '').strip()
            or (project.research_title or '').strip()
            or "Untitled Project"
        )
            
        # 專案名稱即研究題目：轉正 modal 填的 final topic 要同時成為 name。
        # 只寫 research_title 的話，正式卡片顯示 final topic、編輯視窗卻顯示
        # 舊的 name，使用者一改題目就會發現「改了沒反應」——實際上是改到了
        # 另一個欄位。兩欄從轉正這一刻起就必須一致。
        new_project = Project(
            project_id=new_pid,
            name=resolved_title,
            abbreviation=project.abbreviation,
            research_title=resolved_title,
            status='formal',
            classification=project.classification,
            keywords=project.keywords,
            context_background=project.context_background,
            ai_summary="等待系統執行摘要...", 
            members=project.members
        )
        db.session.add(new_project)
        db.session.flush() 
        
        old_survey = PaqSurvey.query.filter_by(project_ref_id=project.id).first()
        if old_survey:
            new_survey = PaqSurvey(
                project_ref_id=new_project.id,
                axis_labels=old_survey.axis_labels,
                axis_tags=old_survey.axis_tags,
                cube_data=old_survey.cube_data
            )
            db.session.add(new_survey)
            
        project.status = 'readonly'

        base_data_path = resolve_data_root()

        old_paq_dir = os.path.join(base_data_path, str(pid), 'paq')
        new_base_dir = os.path.join(base_data_path, new_pid)
        
        records_dir = os.path.join(new_base_dir, 'literature', 'paq_records')
        papers_dir = os.path.join(new_base_dir, 'literature', 'papers')
        os.makedirs(records_dir, exist_ok=True)
        os.makedirs(papers_dir, exist_ok=True)
        os.makedirs(os.path.join(new_base_dir, 'study'), exist_ok=True)
        os.makedirs(os.path.join(new_base_dir, 'manuscript'), exist_ok=True)
        os.makedirs(os.path.join(new_base_dir, 'submit'), exist_ok=True)

        if os.path.exists(old_paq_dir):
            tax_files = glob.glob(os.path.join(old_paq_dir, 'paq_taxonomy', '*.json'))
            if tax_files:
                latest_tax = max(tax_files, key=os.path.getmtime)
                shutil.copy(latest_tax, records_dir)
                
            cube_files = glob.glob(os.path.join(old_paq_dir, 'paq_matrix', '*.json'))
            if cube_files:
                latest_cube = max(cube_files, key=os.path.getmtime)
                shutil.copy(latest_cube, records_dir)
                
            old_chat_dir = os.path.join(old_paq_dir, 'chat')
            if os.path.exists(old_chat_dir):
                shutil.copytree(old_chat_dir, os.path.join(records_dir, 'chat'))

        ensure_formal_project_records(new_project)

        # [Batch B] 複製原 pid 的所有 membership 到 new_pid
        try:
            from app.models import WorkspaceMember, ROLE_ORDER
            old_members = WorkspaceMember.query.filter_by(pid=pid).all()
            for m in old_members:
                # 若 new_pid 尚無此 user 的 membership 則複製
                exists = WorkspaceMember.query.filter_by(
                    user_id=m.user_id, pid=new_pid
                ).first()
                if not exists:
                    new_m = WorkspaceMember(
                        user_id=m.user_id,
                        pid=new_pid,
                        role=m.role,
                    )
                    db.session.add(new_m)
        except Exception:
            logger.warning("[Promote] copy memberships failed for pid=%s -> %s", pid, new_pid, exc_info=True)

        db.session.commit()
        # Round 3 review a M4：回傳正式研究的 pid，前端才能帶使用者過去（原本轉正後停在唯讀快照）。
        return jsonify({'success': True, 'formal_pid': new_pid})
        
    except Exception as e:
        if isinstance(e, BadRequest):
            return jsonify({'success': False, 'message': 'Invalid request'}), 400
        if isinstance(e, Forbidden):
            return jsonify({'success': False, 'message': 'Forbidden'}), 403
        if isinstance(e, Unauthorized):
            return jsonify({'success': False, 'message': 'Unauthorized'}), 401
        db.session.rollback()
        logger.error("[Promote Error] %s", e, exc_info=True)
        return jsonify({'success': False, 'message': "Internal server error"}), 500
