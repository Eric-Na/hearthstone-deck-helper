#!/usr/bin/env python3
"""
핵심 로직 검증 스크립트 (패키지 의존성 없이 실행 가능)
"""
import sys
import ast
from pathlib import Path
from typing import List, Dict, Any

class LogicVerifier:
    def __init__(self, project_root: str):
        self.root = Path(project_root)
        self.passed = 0
        self.failed = 0
        
    def verify_all(self):
        print("=" * 70)
        print("🧪 핵심 로직 검증")
        print("=" * 70)
        print()
        
        self.verify_model_structures()
        self.verify_service_interfaces()
        self.verify_ui_components()
        self.verify_utils()
        
        self.print_summary()
        
    def verify_model_structures(self):
        """모델 구조 검증"""
        print("📦 [1/4] 모델 구조 검증...")
        
        # Card model
        self.check_class_exists("models/card.py", "Card", ["id", "name", "cost", "rarity", "card_class"])
        
        # Deck model
        self.check_class_exists("models/deck.py", "Deck", ["name", "hero_class", "cards", "dust_cost"])
        
        # Database
        self.check_class_exists("models/database.py", "Database", ["get_card", "search_cards", "get_all_cards"])
        
        print()
        
    def verify_service_interfaces(self):
        """서비스 인터페이스 검증"""
        print("⚙️  [2/4] 서비스 인터페이스 검증...")
        
        # Scraper
        self.check_class_exists("services/scraper.py", "HSReplayScraper", ["get_meta_decks", "get_deck_details"])
        
        # Image service
        self.check_class_exists("services/image_service.py", "ImageService", ["download_card_image", "get_card_image_path"])
        
        # OCR engine
        self.check_class_exists("services/ocr_engine.py", "OCREngine", ["recognize_cards", "recognize_text"])
        
        # Collection manager
        self.check_class_exists("services/collection_manager.py", "CollectionManager", ["add_card", "remove_card", "has_card", "get_all_cards"])
        
        # Deck analyzer
        self.check_class_exists("services/deck_analyzer.py", "DeckAnalyzer", ["analyze_deck", "recommend_decks"])
        
        print()
        
    def verify_ui_components(self):
        """UI 컴포넌트 검증"""
        print("🎨 [3/4] UI 컴포넌트 검증...")
        
        # Overlay
        self.check_class_exists("ui/overlay.py", "OverlayWindow", ["show", "hide", "refresh"])
        
        # Widgets
        self.check_class_exists("ui/widgets.py", "CardWidget", [])
        self.check_class_exists("ui/widgets.py", "DeckWidget", [])
        self.check_class_exists("ui/widgets.py", "RecommendationPanel", [])
        
        print()
        
    def verify_utils(self):
        """유틸리티 검증"""
        print("🔧 [4/4] 유틸리티 검증...")
        
        # Deck code parser
        self.check_function_exists("utils/deck_code.py", "parse_deck_code")
        self.check_function_exists("utils/deck_code.py", "encode_deck_code")
        
        # Screenshot
        self.check_class_exists("utils/screenshot.py", "ScreenshotCapture", ["capture", "capture_region"])
        
        # Hotkeys
        self.check_class_exists("utils/hotkeys.py", "HotkeyManager", ["register", "unregister", "start", "stop"])
        
        print()
        
    def check_class_exists(self, file_path: str, class_name: str, methods: List[str]):
        """클래스와 메서드 존재 확인"""
        full_path = self.root / file_path
        
        if not full_path.exists():
            print(f"   ❌ {file_path} 파일 없음")
            self.failed += 1
            return
            
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read())
                
            classes = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
            target_class = None
            
            for cls in classes:
                if cls.name == class_name:
                    target_class = cls
                    break
                    
            if target_class is None:
                print(f"   ❌ {class_name} 클래스가 {file_path}에 없음")
                self.failed += 1
                return
                
            # 메서드 확인
            class_methods = [node.name for node in target_class.body if isinstance(node, ast.FunctionDef)]
            
            missing_methods = []
            for method in methods:
                if method not in class_methods:
                    missing_methods.append(method)
                    
            if missing_methods:
                print(f"   ⚠️  {class_name}: 메서드 누락 - {', '.join(missing_methods)}")
                self.failed += 1
            else:
                method_info = f" ({len(class_methods)} methods)" if class_methods else ""
                print(f"   ✅ {class_name}{method_info}")
                self.passed += 1
                
        except Exception as e:
            print(f"   ❌ {file_path} 파싱 실패: {e}")
            self.failed += 1
            
    def check_function_exists(self, file_path: str, func_name: str):
        """함수 존재 확인"""
        full_path = self.root / file_path
        
        if not full_path.exists():
            print(f"   ❌ {file_path} 파일 없음")
            self.failed += 1
            return
            
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read())
                
            functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
            
            if func_name in functions:
                print(f"   ✅ {func_name}()")
                self.passed += 1
            else:
                print(f"   ❌ {func_name}() 함수가 {file_path}에 없음")
                self.failed += 1
                
        except Exception as e:
            print(f"   ❌ {file_path} 파싱 실패: {e}")
            self.failed += 1
            
    def print_summary(self):
        """검증 결과 요약"""
        print("=" * 70)
        print("📊 로직 검증 결과")
        print("=" * 70)
        print()
        
        total = self.passed + self.failed
        percentage = (self.passed / total * 100) if total > 0 else 0
        
        print(f"✅ 통과: {self.passed}/{total} ({percentage:.1f}%)")
        if self.failed > 0:
            print(f"❌ 실패: {self.failed}/{total}")
            print()
            print("🔴 일부 검증 실패")
            return 1
        else:
            print()
            print("🟢 모든 검증 통과")
            return 0

if __name__ == "__main__":
    import os
    project_root = os.path.dirname(os.path.abspath(__file__))
    verifier = LogicVerifier(project_root)
    exit_code = verifier.verify_all()
    sys.exit(exit_code)
