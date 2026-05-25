"""Contract generation service using LLM.

Generates draft rental agreements, handover acts, and return acts
using templates filled with order/user/equipment data, optionally
enhanced by LLM for natural language clauses.

Generated documents are stored as text and can be converted to PDF
for eIDAS signing.
"""
import json
import datetime as dt
import os
from db import gset, gget, next_id

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")


# -----------------------------------------------------------------------
# Contract templates
# -----------------------------------------------------------------------

TEMPLATES = {
    "rental_agreement": {
        "de": """MIETVERTRAG FÜR BAUMASCHINEN

Vertragsnummer: {order_id}
Datum: {date}

VERMIETER:
{owner_company}
E-Mail: {owner_email}

MIETER:
{renter_company}
E-Mail: {renter_email}

MIETGEGENSTAND:
{equipment_title} (Typ: {equipment_type})
Standort: {equipment_location}

MIETDAUER:
Von: {start_date}
Bis: {end_date}

KOSTEN:
Mietpreis gesamt: {total_price} {currency}
Kaution: {deposit} {currency}
Plattformgebühr: {commission} {currency}

BEDINGUNGEN:
1. Der Mieter verpflichtet sich, die Maschine pfleglich zu behandeln.
2. Die Maschine darf nur im vereinbarten Gebiet eingesetzt werden.
3. Bei Schäden haftet der Mieter gemäß den Versicherungsbedingungen.
4. Die Rückgabe erfolgt im gleichen Zustand wie bei Übernahme.

{additional_clauses}

Unterschrift Vermieter: _______________
Unterschrift Mieter: _______________
""",
        "fr": """CONTRAT DE LOCATION DE MATÉRIEL DE CONSTRUCTION

Numéro de contrat: {order_id}
Date: {date}

BAILLEUR:
{owner_company}
E-mail: {owner_email}

LOCATAIRE:
{renter_company}
E-mail: {renter_email}

OBJET DE LA LOCATION:
{equipment_title} (Type: {equipment_type})
Emplacement: {equipment_location}

DURÉE DE LOCATION:
Du: {start_date}
Au: {end_date}

COÛTS:
Prix total de location: {total_price} {currency}
Caution: {deposit} {currency}
Frais de plateforme: {commission} {currency}

CONDITIONS:
1. Le locataire s'engage à traiter la machine avec soin.
2. La machine ne peut être utilisée que dans la zone convenue.
3. En cas de dommages, le locataire est responsable selon les conditions d'assurance.
4. La restitution doit se faire dans le même état qu'à la réception.

{additional_clauses}

Signature du bailleur: _______________
Signature du locataire: _______________
""",
        "en": """CONSTRUCTION EQUIPMENT RENTAL AGREEMENT

Contract No: {order_id}
Date: {date}

LESSOR:
{owner_company}
Email: {owner_email}

LESSEE:
{renter_company}
Email: {renter_email}

RENTAL EQUIPMENT:
{equipment_title} (Type: {equipment_type})
Location: {equipment_location}

RENTAL PERIOD:
From: {start_date}
To: {end_date}

COSTS:
Total rental price: {total_price} {currency}
Deposit: {deposit} {currency}
Platform fee: {commission} {currency}

TERMS AND CONDITIONS:
1. The lessee undertakes to handle the equipment with due care.
2. The equipment may only be used in the agreed area.
3. In case of damage, the lessee is liable per insurance terms.
4. Return must be in the same condition as at handover.

{additional_clauses}

Lessor signature: _______________
Lessee signature: _______________
""",
        "nl": """HUUROVEREENKOMST VOOR BOUWMATERIEEL

Contractnummer: {order_id}
Datum: {date}

VERHUURDER:
{owner_company}
E-mail: {owner_email}

HUURDER:
{renter_company}
E-mail: {renter_email}

HUUROBJECT:
{equipment_title} (Type: {equipment_type})
Locatie: {equipment_location}

HUURPERIODE:
Van: {start_date}
Tot: {end_date}

KOSTEN:
Totale huurprijs: {total_price} {currency}
Borg: {deposit} {currency}
Platformkosten: {commission} {currency}

VOORWAARDEN:
1. De huurder verplicht zich de machine zorgvuldig te behandelen.
2. De machine mag alleen in het afgesproken gebied worden gebruikt.
3. Bij schade is de huurder aansprakelijk volgens de verzekeringsvoorwaarden.
4. De teruggave moet in dezelfde staat als bij overdracht plaatsvinden.

{additional_clauses}

Handtekening verhuurder: _______________
Handtekening huurder: _______________
""",
    },
    "handover_act": {
        "en": """EQUIPMENT HANDOVER ACT

Order: {order_id} | Date: {date}
Equipment: {equipment_title}
Condition at handover: {condition_score}/100
Damages noted: {damages_summary}

Handed over by: {owner_email}
Received by: {renter_email}

{additional_clauses}
""",
        "de": """ÜBERGABEPROTOKOLL

Auftrag: {order_id} | Datum: {date}
Gerät: {equipment_title}
Zustand bei Übergabe: {condition_score}/100
Festgestellte Schäden: {damages_summary}

Übergeben von: {owner_email}
Empfangen von: {renter_email}

{additional_clauses}
""",
        "fr": """PROCÈS-VERBAL DE REMISE

Commande: {order_id} | Date: {date}
Équipement: {equipment_title}
État à la remise: {condition_score}/100
Dommages constatés: {damages_summary}

Remis par: {owner_email}
Reçu par: {renter_email}

{additional_clauses}
""",
        "nl": """OVERDRACHTSPROTOCOL

Order: {order_id} | Datum: {date}
Apparatuur: {equipment_title}
Conditie bij overdracht: {condition_score}/100
Geconstateerde schade: {damages_summary}

Overgedragen door: {owner_email}
Ontvangen door: {renter_email}

{additional_clauses}
""",
    },
}


def generate_contract(order_id: int, document_type: str, language: str = "en",
                      extra_context: dict = None) -> dict:
    """Generate a contract draft from order data.

    Args:
        order_id: Rental order ID
        document_type: 'rental_agreement' | 'handover_act' | 'return_act'
        language: 'en' | 'de' | 'fr' | 'nl'
        extra_context: Additional data to include
    """
    from models import get_rental_order, get_user, get_equipment

    order = get_rental_order(order_id)
    if not order:
        raise ValueError("Order not found")

    renter = get_user(order["renter_id"]) or {}
    owner = get_user(order["owner_id"]) or {}
    equipment = get_equipment(order["equipment_id"]) or {}

    context = {
        "order_id": order_id,
        "date": dt.datetime.utcnow().strftime("%Y-%m-%d"),
        "owner_company": owner.get("company", owner.get("email", "")),
        "owner_email": owner.get("email", ""),
        "renter_company": renter.get("company", renter.get("email", "")),
        "renter_email": renter.get("email", ""),
        "equipment_title": equipment.get("title", ""),
        "equipment_type": equipment.get("type", ""),
        "equipment_location": equipment.get("location", ""),
        "start_date": order.get("start_date", ""),
        "end_date": order.get("end_date", ""),
        "total_price": order.get("total_price", 0),
        "deposit": order.get("deposit", 0),
        "commission": order.get("commission", 0),
        "currency": "EUR",
        "condition_score": extra_context.get("condition_score", "N/A") if extra_context else "N/A",
        "damages_summary": extra_context.get("damages_summary", "None") if extra_context else "None",
        "additional_clauses": "",
    }

    # Get template
    template_group = TEMPLATES.get(document_type, TEMPLATES.get("rental_agreement"))
    template = template_group.get(language, template_group.get("en", ""))

    # Generate additional clauses with LLM if available
    additional = ""
    if OPENAI_AVAILABLE and OPENAI_API_KEY:
        additional = _generate_additional_clauses(document_type, context, language)

    context["additional_clauses"] = additional

    # Fill template
    document_text = template.format(**context)

    # Store generated contract
    contract_id = next_id("Contract")
    record = {
        "id": contract_id,
        "order_id": order_id,
        "document_type": document_type,
        "language": language,
        "text": document_text,
        "generated_at": dt.datetime.utcnow().isoformat(),
        "llm_enhanced": bool(additional),
    }
    gset("Contract", (str(contract_id),), json.dumps(record, ensure_ascii=False))

    return record


def _generate_additional_clauses(document_type: str, context: dict, language: str) -> str:
    """Use LLM to generate contextual additional clauses."""
    client = openai.OpenAI(api_key=OPENAI_API_KEY)

    lang_names = {"en": "English", "de": "German", "fr": "French", "nl": "Dutch"}
    lang_name = lang_names.get(language, "English")

    prompt = (
        f"Generate 2-3 additional specific clauses for a {document_type.replace('_', ' ')} "
        f"for construction equipment rental. Equipment: {context['equipment_title']} "
        f"({context['equipment_type']}). Write in {lang_name}. "
        f"Be concise, professional, and legally appropriate for EU jurisdictions. "
        f"Return only the clauses, numbered."
    )

    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=300,
        temperature=0.4,
    )
    return response.choices[0].message.content


def get_contract(contract_id: int) -> dict | None:
    raw = gget("Contract", (str(contract_id),))
    return json.loads(raw) if raw else None


def list_contracts_for_order(order_id: int) -> list[dict]:
    results = []
    for key in giter("Contract"):
        if key.startswith("__"):
            continue
        raw = gget("Contract", (key,))
        if raw:
            rec = json.loads(raw)
            if rec.get("order_id") == order_id:
                results.append(rec)
    return results
