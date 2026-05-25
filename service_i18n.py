"""Localization (i18n) service.

Provides multi-language support for API responses and notifications.
Supported languages: English (en), German (de), French (fr), Dutch (nl).
"""

TRANSLATIONS = {
    # --- General ---
    "service_name": {
        "en": "VERA-Rent Portal",
        "de": "VERA-Rent Portal",
        "fr": "Portail VERA-Rent",
        "nl": "VERA-Rent Portaal",
    },
    "not_found": {
        "en": "Not found",
        "de": "Nicht gefunden",
        "fr": "Non trouvé",
        "nl": "Niet gevonden",
    },
    "forbidden": {
        "en": "Access denied",
        "de": "Zugriff verweigert",
        "fr": "Accès refusé",
        "nl": "Toegang geweigerd",
    },
    "internal_error": {
        "en": "Internal server error",
        "de": "Interner Serverfehler",
        "fr": "Erreur interne du serveur",
        "nl": "Interne serverfout",
    },

    # --- Auth ---
    "email_password_required": {
        "en": "Email and password are required",
        "de": "E-Mail und Passwort sind erforderlich",
        "fr": "L'email et le mot de passe sont requis",
        "nl": "E-mail en wachtwoord zijn vereist",
    },
    "invalid_credentials": {
        "en": "Invalid credentials",
        "de": "Ungültige Anmeldedaten",
        "fr": "Identifiants invalides",
        "nl": "Ongeldige inloggegevens",
    },
    "email_already_registered": {
        "en": "Email already registered",
        "de": "E-Mail bereits registriert",
        "fr": "Email déjà enregistré",
        "nl": "E-mail is al geregistreerd",
    },
    "2fa_required": {
        "en": "Two-factor authentication code required",
        "de": "Zwei-Faktor-Authentifizierungscode erforderlich",
        "fr": "Code d'authentification à deux facteurs requis",
        "nl": "Tweefactorauthenticatiecode vereist",
    },
    "2fa_invalid": {
        "en": "Invalid 2FA code",
        "de": "Ungültiger 2FA-Code",
        "fr": "Code 2FA invalide",
        "nl": "Ongeldige 2FA-code",
    },
    "2fa_activated": {
        "en": "Two-factor authentication activated successfully",
        "de": "Zwei-Faktor-Authentifizierung erfolgreich aktiviert",
        "fr": "Authentification à deux facteurs activée avec succès",
        "nl": "Tweefactorauthenticatie succesvol geactiveerd",
    },

    # --- Equipment ---
    "equipment_not_found": {
        "en": "Equipment not found",
        "de": "Gerät nicht gefunden",
        "fr": "Équipement non trouvé",
        "nl": "Apparatuur niet gevonden",
    },
    "equipment_created": {
        "en": "Equipment listing created",
        "de": "Gerätelisting erstellt",
        "fr": "Annonce d'équipement créée",
        "nl": "Apparatuurvermelding aangemaakt",
    },

    # --- Orders ---
    "order_not_found": {
        "en": "Order not found",
        "de": "Bestellung nicht gefunden",
        "fr": "Commande non trouvée",
        "nl": "Bestelling niet gevonden",
    },
    "rating_too_low": {
        "en": "Your rating is too low to book this equipment",
        "de": "Ihre Bewertung ist zu niedrig, um dieses Gerät zu buchen",
        "fr": "Votre note est trop basse pour réserver cet équipement",
        "nl": "Uw beoordeling is te laag om deze apparatuur te boeken",
    },
    "order_confirmed": {
        "en": "Order confirmed",
        "de": "Bestellung bestätigt",
        "fr": "Commande confirmée",
        "nl": "Bestelling bevestigd",
    },
    "order_completed": {
        "en": "Order completed successfully",
        "de": "Bestellung erfolgreich abgeschlossen",
        "fr": "Commande terminée avec succès",
        "nl": "Bestelling succesvol afgerond",
    },

    # --- KYC ---
    "kyc_submitted": {
        "en": "KYC verification submitted",
        "de": "KYC-Verifizierung eingereicht",
        "fr": "Vérification KYC soumise",
        "nl": "KYC-verificatie ingediend",
    },
    "kyc_approved": {
        "en": "KYC verification approved",
        "de": "KYC-Verifizierung genehmigt",
        "fr": "Vérification KYC approuvée",
        "nl": "KYC-verificatie goedgekeurd",
    },
    "kyc_rejected": {
        "en": "KYC verification rejected",
        "de": "KYC-Verifizierung abgelehnt",
        "fr": "Vérification KYC rejetée",
        "nl": "KYC-verificatie afgewezen",
    },

    # --- Escrow ---
    "escrow_created": {
        "en": "Escrow account created",
        "de": "Treuhandkonto erstellt",
        "fr": "Compte séquestre créé",
        "nl": "Escrow-account aangemaakt",
    },
    "escrow_funded": {
        "en": "Escrow funded successfully",
        "de": "Treuhandkonto erfolgreich aufgeladen",
        "fr": "Séquestre financé avec succès",
        "nl": "Escrow succesvol gefinancierd",
    },
    "escrow_released": {
        "en": "Funds released to owner",
        "de": "Mittel an den Vermieter freigegeben",
        "fr": "Fonds libérés au propriétaire",
        "nl": "Gelden vrijgegeven aan eigenaar",
    },

    # --- IoT ---
    "geofence_violation": {
        "en": "Equipment has left the permitted zone!",
        "de": "Gerät hat die erlaubte Zone verlassen!",
        "fr": "L'équipement a quitté la zone autorisée !",
        "nl": "Apparatuur heeft de toegestane zone verlaten!",
    },

    # --- Rating ---
    "rating_factors": {
        "en": "Accuracy | Financial | Performance",
        "de": "Sorgfalt | Finanzen | Leistung",
        "fr": "Précision | Finances | Performance",
        "nl": "Nauwkeurigheid | Financieel | Prestatie",
    },
}

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ["en", "de", "fr", "nl"]


def t(key: str, lang: str = None) -> str:
    """Translate a key to the specified language."""
    if lang is None:
        lang = DEFAULT_LANGUAGE
    if lang not in SUPPORTED_LANGUAGES:
        lang = DEFAULT_LANGUAGE
    entry = TRANSLATIONS.get(key)
    if not entry:
        return key
    return entry.get(lang, entry.get(DEFAULT_LANGUAGE, key))


def get_user_language(request) -> str:
    """Detect user's preferred language from request headers."""
    # Check Accept-Language header
    accept = request.headers.get("Accept-Language", "")
    for lang in SUPPORTED_LANGUAGES:
        if lang in accept.lower():
            return lang
    # Check query param
    lang_param = request.args.get("lang", "")
    if lang_param in SUPPORTED_LANGUAGES:
        return lang_param
    return DEFAULT_LANGUAGE
