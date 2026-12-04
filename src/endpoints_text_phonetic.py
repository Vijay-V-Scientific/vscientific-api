"""Text: spell out text with the NATO phonetic alphabet.

Pure stdlib. Each A-Z/0-9 maps to its code word; spaces and punctuation are
preserved as-is so messages stay readable. Case-insensitive; output is upper.
"""
from fastapi import APIRouter, Form, HTTPException

router = APIRouter()

_MAX = 2000

_NATO = {
    "A": "Alfa", "B": "Bravo", "C": "Charlie", "D": "Delta", "E": "Echo",
    "F": "Foxtrot", "G": "Golf", "H": "Hotel", "I": "India", "J": "Juliett",
    "K": "Kilo", "L": "Lima", "M": "Mike", "N": "November", "O": "Oscar",
    "P": "Papa", "Q": "Quebec", "R": "Romeo", "S": "Sierra", "T": "Tango",
    "U": "Uniform", "V": "Victor", "W": "Whiskey", "X": "X-ray", "Y": "Yankee",
    "Z": "Zulu",
    "0": "Zero", "1": "One", "2": "Two", "3": "Three", "4": "Four",
    "5": "Five", "6": "Six", "7": "Seven", "8": "Eight", "9": "Nine",
}


@router.post("/text/phonetic")
async def text_phonetic(text: str = Form(...), separator: str = Form(" ")) -> dict:
    if len(text) > _MAX:
        raise HTTPException(400, f"text too long (max {_MAX} chars)")
    words = [_NATO.get(ch.upper(), ch) if ch.strip() else ch for ch in text]
    return {"phonetic": separator.join(words), "mapped": sum(1 for ch in text if ch.upper() in _NATO)}
