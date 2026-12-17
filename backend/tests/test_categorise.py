from app.services.categorise import suggest_category


def test_interest_and_fees_are_suggested():
    assert suggest_category("INTEREST CHARGED") == "Interest"
    assert suggest_category("BANK FEE MONTHLY") == "Bank fees"


def test_loans_to_people_are_marked_as_lending():
    assert suggest_category("LOAN TO SAM DOE") == "Lending"


def test_unknown_descriptions_get_no_category():
    assert suggest_category("WOOLWORTHS SANDTON") is None
