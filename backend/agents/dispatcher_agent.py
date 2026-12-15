"""
Dispatcher Agent — generates multi-channel notifications:
  • Chat message (rich, conversational)
  • SMS (concise, 160-char limit)
  • IVR script (spoken, structured pauses)
  • Printable schedule (plain text table)
"""
from datetime import datetime, timedelta

from sqlmodel import Session, select

from agents.state import NeerSetuState, AgentStep
from db.database import engine
from models.models import Farmer, IrrigationSchedule


def _swap_done(state: NeerSetuState) -> bool:
    """True only if consent was given and the ledger recorded the swap."""
    return state.get("consent_decision") == "accepted" and bool(state.get("ledger_updated"))


def _chat_message(state: NeerSetuState) -> str:
    requesting = state.get("farmer_name", "Farmer")
    plot = state.get("extracted_plot", "Unknown Plot")
    crop = state.get("extracted_crop", "crop")
    yielding = state.get("yielding_farmer_name", "Yielding Farmer")
    hours = state.get("hours_yielded", 0)
    comp = state.get("compensation_hours", 0)
    credit = state.get("credit_id", "N/A")
    fwos = state.get("fwos_score", 0)

    if _swap_done(state):
        return (
            f"✅ *NeerSetu Swap Confirmed*\n\n"
            f"🌾 *Emergency Request Resolved*\n"
            f"Farmer: {requesting} | {plot} | Crop: {crop}\n"
            f"Fair Water Opportunity Score: *{fwos}/100*\n\n"
            f"💧 *Swap Details:*\n"
            f"• {yielding} yields *{hours:.1f} hours* now\n"
            f"• {requesting} receives water immediately\n"
            f"• {yielding} earns *{comp:.2f} hours* credit (Water Credit #{credit})\n\n"
            f"📋 *Decision Basis:*\n"
            f"{state.get('fairness_explanation', 'Flow-aware fairness score computed.')}\n\n"
            f"_All parties have been notified. Ledger updated._"
        )
    else:
        return (
            f"⚠️ *NeerSetu — Swap Proposal Rejected*\n\n"
            f"Request from {requesting} ({plot}) could not be resolved via swap.\n"
            f"Reason: {state.get('error') or state.get('consent_reason') or 'Not available'}\n\n"
            f"Alternative options are being evaluated."
        )


def _sms_message(state: NeerSetuState) -> str:
    requesting = state.get("farmer_name", "Farmer")
    yielding = state.get("yielding_farmer_name", "Farmer")
    hours = state.get("hours_yielded", 0)
    comp = state.get("compensation_hours", 0)
    credit = state.get("credit_id", "N/A")

    if not _swap_done(state):
        return f"NEERSETU: No swap arranged for {requesting} yet. We will notify you of alternatives."[:160]
    msg = (
        f"NEERSETU: Swap APPROVED. "
        f"{yielding} yields {hours:.1f}h to {requesting}. "
        f"Credit {comp:.2f}h issued (#{credit}). "
        f"Water starts soon."
    )
    return msg[:160]


def _ivr_script(state: NeerSetuState) -> str:
    requesting = state.get("farmer_name", "Farmer")
    yielding = state.get("yielding_farmer_name", "Farmer")
    hours = state.get("hours_yielded", 0)
    comp = state.get("compensation_hours", 0)
    credit = state.get("credit_id", "N/A")

    if _swap_done(state):
        script = f"""[NeerSetu IVR Script]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
GREETING:
"Namaste. This is NeerSetu, your canal coordination system."

[PAUSE 1 second]

ANNOUNCEMENT:
"An emergency irrigation swap has been approved."

[PAUSE 0.5 seconds]

DETAILS:
"Farmer {requesting} has been granted {hours:.1f} hours of water immediately."

[PAUSE 0.5 seconds]

"Farmer {yielding} has yielded their slot and will receive {comp:.2f} compensated hours."

[PAUSE 0.5 seconds]

CREDIT:
"Water credit number {credit} has been issued to {yielding}."

[PAUSE 0.5 seconds]

CLOSING:
"Thank you for cooperating with NeerSetu's fair water distribution system."
"For assistance, press 1. To hear this again, press 2."

[END]"""
    else:
        script = f"""[NeerSetu IVR Script]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
GREETING:
"Namaste. This is NeerSetu."

[PAUSE 1 second]

ANNOUNCEMENT:
"The emergency swap request from {requesting} was not approved at this time."

[PAUSE 0.5 seconds]

"Our team is evaluating alternative solutions."

[PAUSE 0.5 seconds]

CLOSING:
"Please await further notification. Thank you."

[END]"""

    return script


def _print_schedule(state: NeerSetuState) -> str:
    """Tomorrow's canal roster from the database, marking this request's swap."""
    now = datetime.utcnow()
    done = _swap_done(state)
    yielding_id = state.get("yielding_farmer_id") if done else None
    requesting_id = state.get("farmer_id")

    with Session(engine) as session:
        farmers = session.exec(select(Farmer).order_by(Farmer.canal_position)).all()
        rows = []
        for f in farmers:
            slot = session.exec(
                select(IrrigationSchedule)
                .where(IrrigationSchedule.farmer_id == f.id)
                .order_by(IrrigationSchedule.slot_start)
            ).first()
            slot_txt = (f"{slot.slot_start:%H:%M}–{slot.slot_end:%H:%M}" if slot else "—")
            if f.farmer_id == yielding_id:
                status = "⚡ SWAPPED"
            elif f.farmer_id == requesting_id and done:
                status = "⚡ EMERGENCY"
            elif f.farmer_id == requesting_id:
                status = "⏳ REQUESTED"
            else:
                status = "✓ Scheduled" if slot else "—"
            crop = getattr(f.crop_type, "value", f.crop_type)
            rows.append((f.farmer_id, f.name, f.plot_number, crop, slot_txt, status))

    lines = [
        "═══════════════════════════════════════════════════════",
        "           NEERSETU IRRIGATION SCHEDULE",
        f"           Date: {(now + timedelta(days=1)).strftime('%d %B %Y')}",
        "═══════════════════════════════════════════════════════",
        f"{'ID':<6} {'Farmer':<20} {'Plot':<8} {'Crop':<12} {'Slot':<14} {'Status'}",
        "───────────────────────────────────────────────────────",
    ]
    for fid, name, plt, crop, slot_txt, status in rows:
        lines.append(f"{fid:<6} {name:<20} {plt:<8} {crop:<12} {slot_txt:<14} {status}")
    footer = (
        f"Emergency swap approved. Credit #{state.get('credit_id')} issued."
        if done else "No swap arranged for this request."
    )
    lines += [
        "───────────────────────────────────────────────────────",
        footer,
        "═══════════════════════════════════════════════════════",
    ]
    return "\n".join(lines)


def run_dispatcher_agent(state: NeerSetuState) -> NeerSetuState:
    step: AgentStep = {
        "agent": "Dispatcher Agent",
        "status": "running",
        "output": "",
        "details": {},
    }

    chat = _chat_message(state)
    sms = _sms_message(state)
    ivr = _ivr_script(state)
    schedule = _print_schedule(state)

    state["chat_notification"] = chat
    state["sms_notification"] = sms
    state["ivr_script"] = ivr
    state["print_schedule"] = schedule
    state["completed"] = True

    channels = ["Chat", "SMS", "IVR", "Print Schedule"]
    step["status"] = "complete"
    step["output"] = f"Notifications dispatched via: {', '.join(channels)}"
    step["details"] = {
        "channels": channels,
        "sms_length": len(sms),
        "chat_length": len(chat),
    }

    steps = list(state.get("agent_steps", []))
    steps.append(step)
    state["agent_steps"] = steps
    return state
