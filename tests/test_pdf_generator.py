import pytest
from pdf.pdf_generator import PDFGenerationError, PDFReportGenerator

@pytest.fixture
def developer(): return {'developer_name':'Test Developer','github_username':'test-user','email':'test@example.com'}

def trip_report():
    return {'report_id':'TRIP-TEST-001','generated_on':'2026-11-28 06:00','destination':'Murree','region':'Punjab','category':'Mountains','departure_city':'Islamabad','travellers':2,'days':2,'nights':1,'travel_category':'Standard','transport':'Bus','accommodation':'Hotel','rooms':1,'costs':[('Transportation',5000),('Accommodation',3000)],'total_cost':10000,'cost_per_person':5000,'budget':12000,'remaining':2000,'shortage':0,'status':'Within Budget','itinerary':[{'day':1,'title':'Departure','items':['Travel to Murree.']},{'day':2,'title':'Return','items':['Return to Islamabad.']}],'disclaimer':'Test report.'}

def test_trip_pdf_generation_and_non_overwrite(tmp_path,developer):
    g=PDFReportGenerator(developer); p=tmp_path/'trip.pdf'; assert g.create_trip_pdf(trip_report(),p).exists() and p.stat().st_size>0
    with pytest.raises(FileExistsError): g.create_trip_pdf(trip_report(),p)

def test_budget_pdf_generation(tmp_path,developer):
    g=PDFReportGenerator(developer); r={'report_id':'BUDGET-TEST-001','generated_on':'2026-11-28 06:00','month':'2026-11','budget_type':'Home & Kitchen','total_available':100000,'categories':[{'name':'Food','planned':20000,'actual':5000,'difference':15000,'overspent':False}],'total_planned':20000,'total_actual':5000,'remaining_balance':95000,'savings':95000,'savings_percentage':95,'unallocated':80000,'planned_excess':0,'overspent_categories':[],'overall_overspent':False,'overspent_amount':0,'expenses':[]}; assert g.create_budget_pdf(r,tmp_path/'budget.pdf').exists()

def test_pdf_rejects_missing_required_data(tmp_path,developer):
    with pytest.raises(PDFGenerationError): PDFReportGenerator(developer).create_trip_pdf({'report_id':'bad'},tmp_path/'bad.pdf')


def test_report_generator_requires_confirmation(tmp_path):
    import pytest
    from services.report_generator import ReportGenerator, ReportError
    from utils.data_manager import DataManager
    dm = DataManager(tmp_path)
    with pytest.raises(ReportError, match='confirmed'):
        ReportGenerator(dm).generate_trip_report(None, confirmed=False)
    with pytest.raises(ReportError, match='confirmed'):
        ReportGenerator(dm).generate_budget_report(None, confirmed=False)


def test_report_generator_uses_real_trip_calculations_and_unique_names(tmp_path):
    from pathlib import Path
    from services.report_generator import ReportGenerator
    from services.trip_planner import TripPlanner
    from utils.data_manager import DataManager
    dm = DataManager(Path(__file__).resolve().parents[1])
    # Redirect all writes to the isolated test directory.
    dm.base_dir = tmp_path
    dm.data_dir = tmp_path / 'data'
    dm.config_dir = tmp_path / 'config'
    dm.reports_dir = tmp_path / 'reports'
    dm.config_dir.mkdir(parents=True)
    (dm.config_dir / 'developer.json').write_text(
        '{"developer_name":"Test Developer","github_username":"test-user",'
        '"email":"test@example.com"}', encoding='utf-8')
    planner = TripPlanner.from_data_manager(DataManager(Path(__file__).resolve().parents[1]))
    trip = planner.create_trip(150000, 2, 'Murree', 'Islamabad', 3, 2,
                               'Standard', 'Bus', 'Hotel', 'Mountains')
    evaluation = planner.evaluate(trip)
    generator = ReportGenerator(dm)
    result = generator.generate_trip_report(evaluation, confirmed=True)
    assert result.path.exists()
    assert result.path.name.startswith('trip_report_TRIP-')
    assert result.path.stat().st_size > 0
    pdf_bytes = result.path.read_bytes()
    assert b'test-user' in pdf_bytes and b'test@example.com' in pdf_bytes
    assert len(generator.list_reports()) == 1
