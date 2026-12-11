"""Paletas de cores e CSS da interface (tema claro e escuro)."""

PALETA_ESCURA = {
    "bg": "#181715",
    "bg_grad": "radial-gradient(110% 480px at 85% 0%, #2B241D 0%, #1F1C18 45%, #181715 100%)",
    "card": "#23211E",
    "card_soft": "#2B2824",
    "input_bg": "#1C1B18",
    "border": "#3A3630",
    "amber": "#E06326",
    "amber_hover": "#F07438",
    "amber_active": "#C44D14",
    "amber_shadow": "rgba(224, 99, 38, 0.34)",
    "apricot": "#F0A35E",
    "apricot_bg": "rgba(240, 163, 94, 0.16)",
    "apricot_border": "rgba(240, 163, 94, 0.42)",
    "ink": "#F5EFE6",
    "text": "#DED6CA",
    "muted": "#A89F93",
    "sage_bg": "#1E2D22",
    "sage_text": "#8CD49A",
    "sage_border": "#2F4A36",
    "ring_track": "#3A3630",
    "shadow_card": "0 12px 32px -12px rgba(0, 0, 0, 0.55)",
    "header_bg": "rgba(35, 33, 30, 0.92)",
}

PALETA_CLARA = {
    "bg": "#F5EFE6",
    "bg_grad": "radial-gradient(110% 480px at 85% 0%, #EFE2D0 0%, #F5EFE6 52%, #F5EFE6 100%)",
    "card": "#FBF9F5",
    "card_soft": "#F4ECE1",
    "input_bg": "#FFFFFF",
    "border": "#E4DACB",
    "amber": "#C24D14",
    "amber_hover": "#A83E0C",
    "amber_active": "#8E3308",
    "amber_shadow": "rgba(194, 77, 20, 0.28)",
    "apricot": "#EEA058",
    "apricot_bg": "#FDF0E2",
    "apricot_border": "#E9B47E",
    "ink": "#22201E",
    "text": "#46413B",
    "muted": "#7A7369",
    "sage_bg": "#E4ECE4",
    "sage_text": "#2E5A36",
    "sage_border": "#C5D7C6",
    "ring_track": "#E8DFD1",
    "shadow_card": "0 10px 30px -12px rgba(34, 32, 30, 0.08), 0 2px 6px -1px rgba(34, 32, 30, 0.03)",
    "header_bg": "rgba(251, 249, 245, 0.94)",
}


def gerar_css(tema_escuro: bool) -> str:
    _PALETA = PALETA_ESCURA if tema_escuro else PALETA_CLARA
    return f"""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

      :root {{
        --ui-bg: {_PALETA["bg"]};
        --ui-card: {_PALETA["card"]};
        --ui-card-soft: {_PALETA["card_soft"]};
        --ui-input-bg: {_PALETA["input_bg"]};
        --ui-border: {_PALETA["border"]};
        --ui-amber: {_PALETA["amber"]};
        --ui-amber-hover: {_PALETA["amber_hover"]};
        --ui-amber-active: {_PALETA["amber_active"]};
        --ui-amber-shadow: {_PALETA["amber_shadow"]};
        --ui-apricot: {_PALETA["apricot"]};
        --ui-apricot-bg: {_PALETA["apricot_bg"]};
        --ui-apricot-border: {_PALETA["apricot_border"]};
        --ui-ink: {_PALETA["ink"]};
        --ui-text: {_PALETA["text"]};
        --ui-muted: {_PALETA["muted"]};
        --ui-sage-bg: {_PALETA["sage_bg"]};
        --ui-sage-text: {_PALETA["sage_text"]};
        --ui-sage-border: {_PALETA["sage_border"]};
        --ui-ring-track: {_PALETA["ring_track"]};
        --ui-shadow: {_PALETA["shadow_card"]};
        --ui-header-bg: {_PALETA["header_bg"]};
      }}

      html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--ui-ink);
        scroll-behavior: smooth;
      }}

      header[data-testid="stHeader"],
      [data-testid="stToolbar"],
      [data-testid="stDecoration"],
      [data-testid="stStatusWidget"],
      [data-testid="stAppDeployButton"],
      #MainMenu,
      footer {{
        display: none !important;
        visibility: hidden !important;
        height: 0 !important;
      }}

      .stApp {{
        background: {_PALETA["bg_grad"]};
        color: var(--ui-ink);
      }}

      .stApp p, .stApp span, .stApp label, .stApp li {{
        color: var(--ui-text);
      }}
      .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
        color: var(--ui-ink);
      }}

      .block-container {{
        padding-top: 1.6rem;
        padding-bottom: 4rem;
        max-width: 1000px;
      }}

      div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: var(--ui-card) !important;
        border: 1px solid var(--ui-border) !important;
        border-radius: 22px !important;
        padding: 12px !important;
        box-shadow: var(--ui-shadow) !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease !important;
      }}

      div.stButton > button[kind="primary"] {{
        background-color: var(--ui-amber) !important;
        color: #FFFFFF !important;
        border: 1px solid var(--ui-amber) !important;
        border-radius: 14px !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        min-height: 52px !important;
        padding: 0.7rem 1.75rem !important;
        box-shadow: 0 8px 20px -4px var(--ui-amber-shadow) !important;
        transition: transform 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
      }}
      div.stButton > button[kind="primary"] p,
      div.stButton > button[kind="primary"] span {{
        color: #FFFFFF !important;
      }}
      div.stButton > button[kind="primary"]:hover {{
        background-color: var(--ui-amber-hover) !important;
        border-color: var(--ui-amber-hover) !important;
        transform: translateY(-1.5px) !important;
      }}
      div.stButton > button[kind="primary"]:active {{
        transform: translateY(1px) scale(0.97) !important;
        background-color: var(--ui-amber-active) !important;
      }}

      div.stButton > button[kind="secondary"],
      div.stDownloadButton > button {{
        background-color: var(--ui-card) !important;
        color: var(--ui-ink) !important;
        border: 1px solid var(--ui-border) !important;
        border-radius: 9999px !important;
        font-weight: 700 !important;
        min-height: 44px !important;
        padding: 0.45rem 1.25rem !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
        transition: transform 0.18s ease, border-color 0.18s ease, background-color 0.18s ease !important;
      }}
      div.stButton > button[kind="secondary"] p,
      div.stDownloadButton > button p {{
        color: var(--ui-ink) !important;
      }}
      div.stButton > button[kind="secondary"]:hover,
      div.stDownloadButton > button:hover {{
        background-color: var(--ui-apricot-bg) !important;
        border-color: var(--ui-amber) !important;
        color: var(--ui-amber) !important;
        transform: translateY(-1px) !important;
      }}
      div.stButton > button[kind="secondary"]:hover p,
      div.stDownloadButton > button:hover p {{
        color: var(--ui-amber) !important;
      }}

      div[data-baseweb="input"] > div,
      div[data-baseweb="textarea"] > div,
      div[data-baseweb="select"] > div {{
        border-radius: 14px !important;
        border-color: var(--ui-border) !important;
        background-color: var(--ui-input-bg) !important;
        color: var(--ui-ink) !important;
      }}
      div[data-baseweb="input"] input,
      div[data-baseweb="textarea"] textarea {{
        color: var(--ui-ink) !important;
        -webkit-text-fill-color: var(--ui-ink) !important;
      }}
      div[data-baseweb="input"] > div:focus-within,
      div[data-baseweb="textarea"] > div:focus-within,
      div[data-baseweb="select"] > div:focus-within {{
        border-color: var(--ui-amber) !important;
        box-shadow: 0 0 0 3px var(--ui-apricot-bg) !important;
      }}

      div[data-testid="stExpander"] {{
        background-color: var(--ui-card) !important;
        border: 1px solid var(--ui-border) !important;
        border-radius: 16px !important;
      }}
      div[data-testid="stExpander"] summary,
      div[data-testid="stExpander"] summary p {{
        color: var(--ui-ink) !important;
        font-weight: 600 !important;
      }}

      div[data-testid="stFileUploaderDropzone"] {{
        background-color: var(--ui-card-soft) !important;
        border: 1.5px dashed var(--ui-border) !important;
        border-radius: 16px !important;
      }}
      [data-testid="stFileUploaderDropzone"] button {{
        font-size: 0 !important;
        background-color: var(--ui-card) !important;
        border: 1px solid var(--ui-border) !important;
        border-radius: 9999px !important;
      }}
      [data-testid="stFileUploaderDropzone"] button span {{
        display: none !important;
      }}
      [data-testid="stFileUploaderDropzone"] button::after {{
        content: "Procurar arquivo";
        font-size: 0.84rem !important;
        font-weight: 700 !important;
        color: var(--ui-amber) !important;
      }}
      [data-testid="stFileUploaderDropzoneInstructions"] > div > span,
      [data-testid="stFileUploaderDropzoneInstructions"] > div > small {{
        display: none !important;
      }}
      [data-testid="stFileUploaderDropzoneInstructions"] > div::before {{
        content: "Arraste e solte seu currículo aqui (PDF ou Word)";
        display: block;
        font-size: 0.88rem;
        font-weight: 600;
        color: var(--ui-ink);
      }}
      [data-testid="stFileUploaderDropzoneInstructions"] > div::after {{
        content: "Formatos aceitos: PDF, Word e Texto (até 5 MB)";
        display: block;
        font-size: 0.76rem;
        color: var(--ui-muted);
      }}

      div[data-testid="stSegmentedControl"] {{
        background-color: var(--ui-card-soft) !important;
        border: 1px solid var(--ui-border) !important;
        border-radius: 12px !important;
        padding: 3px !important;
      }}
      div[data-testid="stSegmentedControl"] button {{
        border-radius: 9px !important;
      }}
      div[data-testid="stSegmentedControl"] button[aria-checked="true"] {{
        background-color: var(--ui-card) !important;
        color: var(--ui-amber) !important;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.06) !important;
      }}
      div[data-testid="stSegmentedControl"] button[aria-checked="true"] p {{
        color: var(--ui-amber) !important;
        font-weight: 700 !important;
      }}

      /* Abas editoriais inspiradas no moodboard (Overview | Files | Notes) */
      div[data-baseweb="tab-list"] {{
        background-color: var(--ui-card) !important;
        border: 1px solid var(--ui-border) !important;
        border-radius: 16px !important;
        padding: 6px 12px !important;
        gap: 10px !important;
        margin-bottom: 14px !important;
      }}
      div[data-baseweb="tab-list"] button {{
        background: transparent !important;
        color: var(--ui-muted) !important;
        font-weight: 700 !important;
        padding: 10px 14px !important;
      }}
      div[data-baseweb="tab-list"] button[aria-selected="true"] {{
        color: var(--ui-amber) !important;
      }}
      div[data-baseweb="tab-list"] button[aria-selected="true"] p {{
        color: var(--ui-amber) !important;
      }}
      div[data-baseweb="tab-highlight"] {{
        background-color: var(--ui-amber) !important;
        height: 3px !important;
        border-radius: 9999px !important;
      }}

      div[data-testid="stCode"] pre {{
        background-color: var(--ui-card-soft) !important;
        color: var(--ui-ink) !important;
        border: 1px solid var(--ui-border) !important;
        border-radius: 14px !important;
      }}

      .ui-floating-header {{
        background: var(--ui-header-bg);
        backdrop-filter: blur(12px);
        border: 1px solid var(--ui-border);
        border-radius: 9999px;
        padding: 10px 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        box-shadow: var(--ui-shadow);
      }}

      .ui-amber-mark {{
        color: var(--ui-amber);
      }}

      .ui-highlighter {{
        background-color: var(--ui-apricot-bg);
        color: var(--ui-amber);
        border: 1px solid var(--ui-apricot-border);
        padding: 2px 14px 4px 14px;
        border-radius: 12px;
        display: inline-block;
      }}

      .ui-category-pill {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 9999px;
        background-color: var(--ui-apricot-bg);
        border: 1px solid var(--ui-apricot-border);
        color: var(--ui-amber);
        font-size: 0.74rem;
        font-weight: 800;
        letter-spacing: 0.03em;
        text-transform: uppercase;
      }}

      .ui-status-pill-wait {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 9999px;
        background-color: var(--ui-apricot-bg);
        color: var(--ui-amber);
        font-size: 0.78rem;
        font-weight: 700;
      }}
      .ui-status-pill-ok {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 9999px;
        background-color: var(--ui-sage-bg);
        border: 1px solid var(--ui-sage-border);
        color: var(--ui-sage-text);
        font-size: 0.78rem;
        font-weight: 700;
      }}

      .ui-inner-elevated {{
        background: var(--ui-card);
        border: 1px solid var(--ui-border);
        border-radius: 20px;
        padding: 22px;
        box-shadow: var(--ui-shadow);
      }}

      .ui-draft-saved {{
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 12px 16px;
        border-radius: 16px;
        background-color: var(--ui-card-soft);
        border: 1px solid var(--ui-border);
        margin-top: 8px;
      }}
      .ui-draft-icon {{
        width: 30px;
        height: 30px;
        border-radius: 9999px;
        background-color: var(--ui-sage-bg);
        border: 1px solid var(--ui-sage-border);
        color: var(--ui-sage-text);
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        flex-shrink: 0;
      }}

      .ui-chat-row {{
        display: flex;
        align-items: flex-start;
        gap: 12px;
        margin-bottom: 10px;
      }}
      .ui-chat-avatar {{
        width: 30px;
        height: 30px;
        border-radius: 9999px;
        background-color: var(--ui-card-soft);
        border: 1px solid var(--ui-border);
        color: var(--ui-ink);
        font-size: 0.78rem;
        font-weight: 800;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        margin-top: 2px;
      }}
      .ui-chat-bubble {{
        background-color: var(--ui-card-soft);
        border: 1px solid var(--ui-border);
        color: var(--ui-text);
        padding: 10px 16px;
        border-radius: 16px;
        font-size: 0.89rem;
        line-height: 1.55;
        display: inline-block;
      }}
      .ui-chat-bubble-highlight {{
        background-color: var(--ui-input-bg);
        border: 1.5px solid var(--ui-amber);
        color: var(--ui-ink);
        padding: 12px 16px;
        border-radius: 16px;
        font-size: 0.89rem;
        line-height: 1.55;
        display: inline-block;
      }}

      .kw-match {{
        background-color: var(--ui-sage-bg);
        color: var(--ui-sage-text);
        border: 1px solid var(--ui-sage-border);
        font-weight: 700;
        padding: 2px 9px;
        border-radius: 8px;
        display: inline-block;
        margin: 2px 2px;
        font-size: 0.83rem;
      }}

      .kw-missing {{
        background-color: var(--ui-apricot-bg);
        color: var(--ui-amber);
        border: 1px dashed var(--ui-amber);
        font-weight: 700;
        padding: 2px 9px;
        border-radius: 8px;
        display: inline-block;
        margin: 2px 2px;
        font-size: 0.83rem;
      }}

      .ui-grid-compare {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(290px, 1fr));
        gap: 18px;
      }}

      @keyframes ringDraw {{
        from {{ stroke-dasharray: 0, 100; }}
      }}
      .ring-animated {{
        animation: ringDraw 0.95s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}

      @keyframes barGrow {{
        from {{ transform: scaleX(0); }}
        to {{ transform: scaleX(1); }}
      }}
      .bar-animated {{
        transform-origin: left;
        animation: barGrow 0.8s cubic-bezier(0.22, 1, 0.36, 1) forwards;
      }}
    </style>
    """
