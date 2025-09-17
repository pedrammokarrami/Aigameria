from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import User, Message, UserInsights
from schemas import ChatMessageRequest, ChatMessageResponse, ChatHistoryResponse, ChatSendResponse, ChatErrorResponse
from auth import get_current_active_user
from services.chat_service import generate_bot_reply

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/{bot_id}", response_model=ChatSendResponse)
async def send_message(
    bot_id: str,
    message_data: ChatMessageRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Send a message to a bot and get a reply.
    
    Args:
        bot_id: The bot identifier (e.g., "petros")
        message_data: The message content
        current_user: The authenticated user
        db: Database session
        
    Returns:
        The bot's reply message
    """
    try:
        # Validate bot_id
        if not bot_id or len(bot_id.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid bot_id"
            )
        
        # Validate message content
        if not message_data.content or len(message_data.content.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message content cannot be empty"
            )
        
        # Store user message in database
        user_message = Message(
            sender_id=current_user.id,
            recipient_id=None,  # Bot messages have no recipient_id
            bot_id=bot_id,
            content=message_data.content.strip()
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
        
        # Generate bot reply
        bot_reply_content = generate_bot_reply(bot_id, message_data.content.strip())
        
        # Store bot message in database
        bot_message = Message(
            sender_id=None,  # Bot messages have no sender_id
            recipient_id=current_user.id,
            bot_id=bot_id,
            content=bot_reply_content
        )
        db.add(bot_message)
        db.commit()
        db.refresh(bot_message)
        
        # Increment user recognition/XP minimally
        try:
            insights = db.query(UserInsights).filter(UserInsights.user_id == current_user.id).first()
            if not insights:
                insights = UserInsights(user_id=current_user.id, knowledge_score=0, traits=[])
                db.add(insights)
                db.commit()
                db.refresh(insights)
            # Increment by 1 up to 100
            new_score = min(100, (insights.knowledge_score or 0) + 1)
            if new_score != insights.knowledge_score:
                insights.knowledge_score = new_score
                db.commit()
                db.refresh(insights)
        except Exception as xp_err:
            # Do not block chat on XP failure
            print(f"XP increment error: {xp_err}")

        # Return both user and bot messages
        return ChatSendResponse(
            user_message=ChatMessageResponse(
                id=user_message.id,
                sender_id=user_message.sender_id,
                recipient_id=user_message.recipient_id,
                bot_id=user_message.bot_id,
                content=user_message.content,
                created_at=user_message.created_at
            ),
            bot_message=ChatMessageResponse(
                id=bot_message.id,
                sender_id=bot_message.sender_id,
                recipient_id=bot_message.recipient_id,
                bot_id=bot_message.bot_id,
                content=bot_message.content,
                created_at=bot_message.created_at
            )
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in send_message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/{bot_id}/history", response_model=ChatHistoryResponse)
async def get_chat_history(
    bot_id: str,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    Get chat history with a specific bot.
    
    Args:
        bot_id: The bot identifier
        limit: Maximum number of messages to return (1-1000)
        offset: Number of messages to skip
        current_user: The authenticated user
        db: Database session
        
    Returns:
        List of messages in chronological order
    """
    try:
        # Validate bot_id
        if not bot_id or len(bot_id.strip()) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid bot_id"
            )
        
        # Query messages for this user and bot
        messages = db.query(Message).filter(
            (Message.sender_id == current_user.id) | (Message.recipient_id == current_user.id),
            Message.bot_id == bot_id
        ).order_by(Message.created_at.asc()).offset(offset).limit(limit).all()
        
        # Convert to response format
        message_responses = [
            ChatMessageResponse(
                id=msg.id,
                sender_id=msg.sender_id,
                recipient_id=msg.recipient_id,
                bot_id=msg.bot_id,
                content=msg.content,
                created_at=msg.created_at
            )
            for msg in messages
        ]
        
        return ChatHistoryResponse(messages=message_responses)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in get_chat_history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
