import pytest
from utils.validators import ValidationError, validate_budget, validate_days, validate_nights, validate_travellers, validate_email, validate_date, validate_amount, validate_budget_type

@pytest.mark.parametrize('value,expected',[('100000',100000.0),(100000,100000.0),('100,000',100000.0)])
def test_valid_budget_values(value,expected): assert validate_budget(value)==expected
@pytest.mark.parametrize('value',[0,-1,'','abc'])
def test_invalid_budget_values(value):
    with pytest.raises(ValidationError): validate_budget(value)
@pytest.mark.parametrize('days,nights',[(1,0),(3,2),(5,5)])
def test_valid_nights(days,nights): assert validate_nights(nights,days)==nights
def test_invalid_nights():
    with pytest.raises(ValidationError): validate_nights(6,5)
def test_boundary_values():
    assert validate_travellers(1)==1 and validate_days(1)==1 and validate_amount(0)==0
    assert validate_email('person@example.com')=='person@example.com' and validate_date('2026-11-28')=='2026-11-28' and validate_budget_type('home & kitchen')=='Home & Kitchen'


@pytest.mark.parametrize('value',[1, 50, '2'])
def test_valid_traveller_limits(value):
    from utils.validators import validate_travellers
    assert validate_travellers(value) in range(1, 51)


@pytest.mark.parametrize('value',[0, -1, 51, 'many'])
def test_invalid_traveller_limits(value):
    from utils.validators import validate_travellers, ValidationError
    with pytest.raises(ValidationError):
        validate_travellers(value)


@pytest.mark.parametrize('value',[1, 30, '7'])
def test_valid_trip_days(value):
    from utils.validators import validate_days
    assert validate_days(value) in range(1, 31)


@pytest.mark.parametrize('value',[0, -1, 31, 'long'])
def test_invalid_trip_days(value):
    from utils.validators import validate_days, ValidationError
    with pytest.raises(ValidationError):
        validate_days(value)
