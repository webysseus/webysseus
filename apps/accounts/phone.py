import re


DIGIT_TRANSLATION = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)


def normalize_phone_number(phone_number: str) -> str:

    if not isinstance(phone_number, str):
        raise ValueError("Phone number must be text.")

    number = phone_number.translate(DIGIT_TRANSLATION)

    number = re.sub(r"[\s().-]", "", number)

    if number.startswith("0098"):
        number = "+98" + number[4:]

    if number.startswith("09") and len(number) == 11:
        number = "+98" + number[1:]

    elif number.startswith("989") and len(number) == 12:
        number = "+" + number

    elif number.startswith("9") and len(number) == 10:
        number = "+98" + number

    if not re.fullmatch(r"\+[1-9]\d{7,14}", number):
        raise ValueError(
            "Invalid phone number. Use an Iranian mobile "
            "number or an international E.164 number."
        )

    return number