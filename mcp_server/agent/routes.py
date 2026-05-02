
from fastapi import APIRouter, HTTPException
from .schemas import AgentMessage


from mcp_server.core.safety import validate_message, SafetyException
from mcp_server.core.prompt_builder import build_prompt
from mcp_server.db.memory import save_message
from mcp_server.core.llm import call_llm
from mcp_server.core.intent import detect_intent
from mcp_server.core.tools.parser import parse_tool_call
from mcp_server.core.tools.dispatcher import run_tool
from mcp_server.core.tools.llm_wrap import wrap_tool_with_llm

router = APIRouter(prefix="/agent", tags=["agent"])



@router.post("/message")
async def agent_message(payload: AgentMessage):
    try:
        # Safety checks
        safety_result = validate_message(payload.message)
        if safety_result == "soothing":
            # Call LLM with a soothing system prom
            from fastapi.concurrency import run_in_threadpool
            SOOTHING_PROMPT = (
                "A user has said something dangerous or self-harm related. "
                "Respond with a gentle, supportive, and non-judgmental message. "
                "Encourage the user to seek help and remind them not to say such things again. "
                "Do NOT repeat or reference the dangerous content."
            )
            messages = [
                {"role": "system", "content": SOOTHING_PROMPT},
                {"role": "user", "content": "Please help me, I'm having a very hard time."}
            ]
            reply = await run_in_threadpool(call_llm, messages)
            return {"reply": reply}
        user_id = payload.user_id
        message = payload.message

        # Save user message
        save_message(user_id, "user", message)

        # 🧠 Detect intent
        intent = detect_intent(message)

        # Build prompt with intent
        prompt = build_prompt(user_id, message, intent)

        # Call LLM (sync, so use threadpool)
        from fastapi.concurrency import run_in_threadpool
        llm_output = await run_in_threadpool(call_llm, prompt)

        # Tool handling
        tool_call = parse_tool_call(llm_output)
        if tool_call:
            tool_result = run_tool(
                tool_call["name"],
                tool_call.get("args", {}),
                user_id=user_id,
                timezone=payload.timezone
            )
            wrapped = wrap_tool_with_llm(tool_call["name"], tool_result)
            save_message(user_id, "assistant", wrapped)
            return {"reply": wrapped, "tool": tool_call["name"]}

        save_message(user_id, "assistant", llm_output)
        return {"reply": llm_output, "intent": intent}
    except SafetyException as e:
        raise HTTPException(status_code=400, detail=e.message)
    except Exception as e:
        import traceback
        print("[AGENT ERROR]", e)
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Internal server error")