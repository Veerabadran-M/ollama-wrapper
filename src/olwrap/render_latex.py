from pylatexenc.latex2text import LatexNodes2Text
import re

# Compiled regex patterns
RE_SUP_BRACES   = re.compile(r'\^\{(.*?)\}')
RE_SUB_BRACES   = re.compile(r'\_\{(.*?)\}')
RE_SUP_PARENS   = re.compile(r'\^\((.*?)\)')
RE_SUB_PARENS   = re.compile(r'\_\((.*?)\)')
RE_SUP_BARE     = re.compile(r'\^([a-zA-Z0-9]+)')
RE_SUB_BARE     = re.compile(r'\_([a-zA-Z0-9]+)')
RE_DISPLAY_MATH = re.compile(r'\$\$(.*?)\$\$', re.DOTALL)
RE_INLINE_MATH  = re.compile(r'\$(.*?)\$')

# Unicode scripts & LaTeX → Markdown
SUPERSCRIPTS = {
    '0':'⁰','1':'¹','2':'²','3':'³','4':'⁴','5':'⁵','6':'⁶','7':'⁷','8':'⁸','9':'⁹',
    '+':'⁺','-':'⁻','=':'⁼','(':'⁽',')':'⁾','a':'ᵃ','b':'ᵇ','c':'ᶜ','d':'ᵈ','e':'ᵉ',
    'f':'ᶠ','g':'ᵍ','h':'ʰ','i':'ⁱ','j':'ʲ','k':'ᵏ','l':'ˡ','m':'ᵐ','n':'ⁿ','o':'ᵒ',
    'p':'ᵖ','r':'ʳ','s':'ˢ','t':'ᵗ','u':'ᵘ','v':'ᵛ','w':'ʷ','x':'ˣ','y':'ʸ','z':'ᶻ',
}
SUBSCRIPTS = {
    '0':'₀','1':'₁','2':'₂','3':'₃','4':'₄','5':'₅','6':'₆','7':'₇','8':'₈','9':'₉',
    '+':'₊','-':'₋','=':'₌','(':'₍',')':'₎','a':'ₐ','e':'ₑ','h':'ₕ','i':'ᵢ','j':'ⱼ',
    'k':'ₖ','l':'ₗ','m':'ₘ','n':'ₙ','o':'ₒ','p':'ₚ','r':'ᵣ','s':'ₛ','t':'ₜ','u':'ᵤ',
    'v':'ᵥ','x':'ₓ','y':'ᵧ',
}

def xlat(s: str, mapping: dict) -> str:
    return "".join(mapping.get(c, c) for c in s)

def unicode_scripts(text: str) -> str:
    text = RE_SUP_BRACES.sub(lambda m: xlat(m.group(1), SUPERSCRIPTS), text)
    text = RE_SUB_BRACES.sub(lambda m: xlat(m.group(1), SUBSCRIPTS),   text)
    text = RE_SUP_PARENS.sub(lambda m: xlat(m.group(1), SUPERSCRIPTS), text)
    text = RE_SUB_PARENS.sub(lambda m: xlat(m.group(1), SUBSCRIPTS),   text)
    text = RE_SUP_BARE.sub(  lambda m: xlat(m.group(1), SUPERSCRIPTS), text)
    text = RE_SUB_BARE.sub(  lambda m: xlat(m.group(1), SUBSCRIPTS),   text)
    return text

def latex_to_md(text: str) -> str:
    if "$" not in text and "\\" not in text:
        return text
    text = text.replace(r'\[', '$$').replace(r'\]', '$$')
    text = text.replace(r'\(', '$').replace(r'\)', '$')
    def replace_math(m):
        try:
            parsed = LatexNodes2Text(math_mode='text').latex_to_text(m.group(1))
            return unicode_scripts(parsed)
        except Exception:
            return unicode_scripts(m.group(1))
    text = RE_DISPLAY_MATH.sub(replace_math, text)
    text = RE_INLINE_MATH.sub(replace_math, text)
    return text