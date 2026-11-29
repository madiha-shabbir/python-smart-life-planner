import json
from utils.data_manager import DataManager, generate_id

def test_json_save_and_load_round_trip(tmp_path):
    p=tmp_path/'sample.json'; data=[{'name':'Test','amount':100}]; assert DataManager.save_json(p,data); assert DataManager.load_json(p)==data

def test_corrupted_collection_is_backed_up(tmp_path):
    d=tmp_path/'data'; d.mkdir(); p=d/'trips.json'; p.write_text('{bad json',encoding='utf-8')
    m=DataManager(tmp_path); assert m.load_trips()==[]; assert m.take_warnings(); assert list(d.glob('trips.corrupted-*.json'))

def test_initialize_data_files(tmp_path):
    m=DataManager(tmp_path); created=m.initialize_data_files(); assert {'trips.json','budgets.json','reports_index.json'} <= set(created); assert json.loads((tmp_path/'data/trips.json').read_text())==[]

def test_generated_ids_are_distinct():
    a,b=generate_id('TRIP'),generate_id('TRIP'); assert a!=b and a.startswith('TRIP-')


def test_missing_empty_and_corrupted_json_use_safe_defaults(tmp_path):
    missing = tmp_path / 'missing.json'
    empty = tmp_path / 'empty.json'
    corrupted = tmp_path / 'corrupted.json'
    empty.write_text('   ', encoding='utf-8')
    corrupted.write_text('{oops', encoding='utf-8')
    assert DataManager.load_json(missing, default=[]) == []
    assert DataManager.load_json(empty, default={}) == {}
    assert DataManager.load_json(corrupted, default=[]) == []


def test_invalid_developer_config_and_email_are_rejected(tmp_path):
    import pytest
    from utils.data_manager import DataError
    dm = DataManager(tmp_path)
    dm.config_dir.mkdir(parents=True)
    (dm.config_dir / 'developer.json').write_text(
        '{"developer_name":"Test","github_username":"test","email":"bad-email"}',
        encoding='utf-8')
    with pytest.raises(DataError):
        dm.load_developer_config()
