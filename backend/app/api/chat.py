from app.core.ai_usage import ai_request
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models import ChatMessage, User
from app.schemas.chat import ChatRequest
from app.agents.career import build_tools
from app.agents.loop import SYSTEM, AgentError, run_loop
from app.services.chat_llm import groq_complete
from app.services.agent_safety import (
    GROUNDING_RULES,
    guard_result
)

router = APIRouter(prefix='/chat', tags=['AI Career Agent'])


def history_rows(db, user_id, limit):
    rows = db.query(ChatMessage).filter(ChatMessage.user_id == user_id,
        ChatMessage.role.in_(['user', 'assistant'])).order_by(ChatMessage.id.desc()).limit(limit).all()
    return list(reversed(rows))


@router.post('', dependencies=[Depends(ai_request)])
def chat(data: ChatRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not data.consent_to_ai_processing:
        raise HTTPException(400, 'Consent required: Groq and Cloudflare may receive your question, recent chat, resume profile and retrieved job data')
    uid = user.id
    history = [{'role': m.role, 'content': m.content[:1200]} for m in history_rows(db, uid, 6)]
    db.commit()
    tools = build_tools(db, user)
    try:
        result = run_loop([
            {
                'role': 'system',
                'content': SYSTEM + "\n" + GROUNDING_RULES
            },
            *history,
            {
                'role': 'user',
                'content': data.message
            }
        ],
            tools,
            groq_complete
        )
        result = guard_result(result)
    except AgentError as exc:
        db.rollback()
        raise HTTPException(502, str(exc))
    db.add_all([ChatMessage(user_id=uid, role='user', content=data.message),
                ChatMessage(user_id=uid, role='assistant', content=result['answer'])])
    db.commit()
    return result


@router.get('/history')
def history(limit: int = Query(50, ge=1, le=100), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [{'id': m.id, 'role': m.role, 'content': m.content, 'created_at': m.created_at}
            for m in history_rows(db, user.id, limit)]


@router.delete('/history')
def clear_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = db.query(ChatMessage).filter(ChatMessage.user_id == user.id).delete(synchronize_session=False)
    db.commit()
    return {'deleted': count}
