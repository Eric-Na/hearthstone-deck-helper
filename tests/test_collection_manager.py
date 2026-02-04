"""
Tests for CollectionManager service.
"""

import json
import tempfile
from pathlib import Path

from services.collection_manager import CollectionManager


def test_init_creates_new_collection():
    """Test that initializing creates a new collection file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file))
        
        assert collection_file.exists()
        assert cm.get_all_cards() == {}


def test_add_card():
    """Test adding cards to collection."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("CS2_189", quantity=2)
        assert cm.get_card_quantity("CS2_189") == 2
        
        cm.add_card("CS2_189", quantity=1)
        assert cm.get_card_quantity("CS2_189") == 3


def test_add_golden_card():
    """Test adding golden cards."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("EX1_001", quantity=1, golden=True)
        assert cm.get_card_quantity("EX1_001", golden=True) == 1
        assert cm.get_card_quantity("EX1_001", golden=False) == 0


def test_remove_card():
    """Test removing cards from collection."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("CS2_189", quantity=3)
        cm.remove_card("CS2_189", quantity=1)
        assert cm.get_card_quantity("CS2_189") == 2
        
        cm.remove_card("CS2_189", quantity=2)
        assert "CS2_189" not in cm.get_all_cards()


def test_update_card():
    """Test updating card quantity."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("CS2_189", quantity=2)
        cm.update_card("CS2_189", quantity=5)
        assert cm.get_card_quantity("CS2_189") == 5
        
        cm.update_card("CS2_189", quantity=0)
        assert "CS2_189" not in cm.get_all_cards()


def test_has_card():
    """Test checking if card is owned."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        assert cm.has_card("CS2_189") is False
        
        cm.add_card("CS2_189", quantity=1)
        assert cm.has_card("CS2_189") is True


def test_get_card_quantity():
    """Test getting card quantity."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        assert cm.get_card_quantity("CS2_189") == 0
        
        cm.add_card("CS2_189", quantity=2)
        assert cm.get_card_quantity("CS2_189") == 2


def test_get_all_cards():
    """Test getting full collection."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("CS2_189", quantity=2)
        cm.add_card("EX1_001", quantity=1, golden=True)
        
        all_cards = cm.get_all_cards()
        assert len(all_cards) == 2
        assert all_cards["CS2_189"]["normal"] == 2
        assert all_cards["EX1_001"]["golden"] == 1


def test_save_and_load():
    """Test saving and loading collection."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        
        cm1 = CollectionManager(str(collection_file))
        cm1.add_card("CS2_189", quantity=2)
        cm1.add_card("EX1_001", quantity=1, golden=True)
        cm1.save()
        
        cm2 = CollectionManager(str(collection_file))
        assert cm2.get_card_quantity("CS2_189") == 2
        assert cm2.get_card_quantity("EX1_001", golden=True) == 1


def test_json_format():
    """Test that JSON format matches specification."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file))
        
        cm.add_card("CS2_189", quantity=2)
        cm.add_card("EX1_001", quantity=1, golden=1)
        cm.save()
        
        with open(collection_file) as f:
            data = json.load(f)
        
        assert data["version"] == "1.0"
        assert "last_updated" in data
        assert "cards" in data
        assert data["cards"]["CS2_189"]["normal"] == 2
        assert data["cards"]["EX1_001"]["golden"] == 1


def test_import_from_ocr():
    """Test bulk import from OCR results."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        ocr_results = [
            {"card_id": "CS2_189", "method": "ocr"},
            {"card_id": "EX1_001", "method": "golden"},
            {"card_id": "NEW_001", "method": "ocr"},
        ]
        
        summary = cm.import_from_ocr(ocr_results)
        
        assert summary["imported"] == 3
        assert summary["skipped"] == 0
        assert len(summary["errors"]) == 0
        
        assert cm.has_card("CS2_189")
        assert cm.has_card("EX1_001", golden=True)
        assert cm.has_card("NEW_001")


def test_import_from_ocr_with_errors():
    """Test import handles missing card_id."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        ocr_results = [
            {"card_id": "CS2_189", "method": "ocr"},
            {"method": "ocr"},
            {"card_id": "EX1_001", "method": "ocr"},
        ]
        
        summary = cm.import_from_ocr(ocr_results)
        
        assert summary["imported"] == 2
        assert summary["skipped"] == 1
        assert len(summary["errors"]) == 1


def test_import_clears_existing():
    """Test import with clear_before_import flag."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("OLD_001", quantity=1)
        assert cm.has_card("OLD_001")
        
        ocr_results = [
            {"card_id": "NEW_001", "method": "ocr"},
        ]
        
        cm.import_from_ocr(ocr_results, clear_before_import=True)
        
        assert not cm.has_card("OLD_001")
        assert cm.has_card("NEW_001")


def test_get_collection_stats():
    """Test collection statistics."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("CS2_189", quantity=2)
        cm.add_card("EX1_001", quantity=1, golden=True)
        cm.add_card("NEW_001", quantity=1)
        
        stats = cm.get_collection_stats()
        
        assert stats["total_cards"] == 4
        assert stats["total_unique"] == 3
        assert stats["total_golden"] == 1


def test_clear():
    """Test clearing collection."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("CS2_189", quantity=2)
        cm.add_card("EX1_001", quantity=1)
        
        cm.clear()
        
        assert len(cm.get_all_cards()) == 0


def test_invalid_card_id():
    """Test handling of invalid card IDs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        cm.add_card("", quantity=1)
        cm.add_card(None, quantity=1)
        
        assert len(cm.get_all_cards()) == 0


def test_negative_quantity_raises_error():
    """Test that negative quantities raise ValueError."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        cm = CollectionManager(str(collection_file), auto_save=False)
        
        try:
            cm.add_card("CS2_189", quantity=-1)
            assert False, "Should have raised ValueError"
        except ValueError:
            pass


def test_auto_save():
    """Test auto-save functionality."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        
        cm = CollectionManager(str(collection_file), auto_save=True)
        cm.add_card("CS2_189", quantity=2)
        
        cm2 = CollectionManager(str(collection_file))
        assert cm2.get_card_quantity("CS2_189") == 2


def test_corrupted_json_backup():
    """Test that corrupted JSON files are backed up."""
    with tempfile.TemporaryDirectory() as tmpdir:
        collection_file = Path(tmpdir) / "test_collection.json"
        
        collection_file.write_text("{ invalid json }")
        
        cm = CollectionManager(str(collection_file))
        
        backup_file = collection_file.with_suffix(".backup")
        assert backup_file.exists()
        assert cm.get_all_cards() == {}
