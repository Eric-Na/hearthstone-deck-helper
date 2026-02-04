#!/usr/bin/env python3
"""
프로젝트 구조 및 로직 검증 스크립트
패키지 의존성 없이 실행 가능한 검증 수행
"""
import os
import sys
import ast
import json
from pathlib import Path
from typing import Dict, List, Set

class ProjectVerifier:
    def __init__(self, project_root: str):
        self.root = Path(project_root)
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.info: List[str] = []
        
    def verify_all(self):
        """모든 검증 수행"""
        print("=" * 70)
        print("🔍 Hearthstone Deck Helper - 프로젝트 검증")
        print("=" * 70)
        print()
        
        self.verify_directory_structure()
        self.verify_python_files()
        self.verify_imports()
        self.verify_config()
        self.verify_data_files()
        self.verify_documentation()
        
        self.print_summary()
        
    def verify_directory_structure(self):
        """디렉토리 구조 검증"""
        print("📁 [1/6] 디렉토리 구조 검증...")
        
        required_dirs = [
            "models",
            "services", 
            "ui",
            "utils",
            "data",
            "scripts",
            "tests"
        ]
        
        for dir_name in required_dirs:
            dir_path = self.root / dir_name
            if dir_path.exists():
                self.info.append(f"✓ {dir_name}/ 존재")
            else:
                self.errors.append(f"✗ {dir_name}/ 디렉토리 없음")
                
        print(f"   ✅ {len([i for i in self.info if '존재' in i])}/{len(required_dirs)} 디렉토리 확인")
        print()
        
    def verify_python_files(self):
        """Python 파일 검증"""
        print("🐍 [2/6] Python 파일 검증...")
        
        required_files = {
            "main.py": "진입점",
            "config.py": "설정",
            "models/__init__.py": "모델 패키지",
            "models/card.py": "카드 모델",
            "models/deck.py": "덱 모델",
            "models/database.py": "데이터베이스",
            "services/__init__.py": "서비스 패키지",
            "services/scraper.py": "스크래퍼",
            "services/image_service.py": "이미지 서비스",
            "services/ocr_engine.py": "OCR 엔진",
            "services/collection_manager.py": "컬렉션 관리",
            "services/deck_analyzer.py": "덱 분석기",
            "ui/__init__.py": "UI 패키지",
            "ui/overlay.py": "오버레이",
            "ui/widgets.py": "위젯",
            "ui/styles.py": "스타일",
            "utils/__init__.py": "유틸 패키지",
            "utils/deck_code.py": "덱 코드 파서",
            "utils/screenshot.py": "스크린샷",
            "utils/hotkeys.py": "핫키",
        }
        
        file_count = 0
        for file_path, description in required_files.items():
            full_path = self.root / file_path
            if full_path.exists():
                size = full_path.stat().st_size
                self.info.append(f"✓ {file_path} ({size:,} bytes) - {description}")
                file_count += 1
            else:
                self.errors.append(f"✗ {file_path} 없음")
                
        print(f"   ✅ {file_count}/{len(required_files)} 필수 파일 확인")
        print()
        
    def verify_imports(self):
        """Import 구조 검증"""
        print("📦 [3/6] Import 구조 검증...")
        
        import_map: Dict[str, Set[str]] = {}
        py_files = list(self.root.glob("**/*.py"))
        py_files = [f for f in py_files if "venv" not in str(f) and "__pycache__" not in str(f)]
        
        for py_file in py_files:
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    tree = ast.parse(f.read(), filename=str(py_file))
                    
                imports = set()
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            imports.add(alias.name.split('.')[0])
                    elif isinstance(node, ast.ImportFrom):
                        if node.module:
                            imports.add(node.module.split('.')[0])
                            
                rel_path = py_file.relative_to(self.root)
                import_map[str(rel_path)] = imports
            except Exception as e:
                self.warnings.append(f"⚠ {py_file.name}: import 파싱 실패 - {e}")
                
        # 외부 의존성 확인
        external_deps = set()
        for imports in import_map.values():
            for imp in imports:
                if imp not in ['models', 'services', 'ui', 'utils', 'config', 'test_overlay', 'test_recommendation_panel']:
                    external_deps.add(imp)
                    
        expected_deps = {
            'PyQt6', 'requests', 'bs4', 'hearthstone', 'PIL', 
            'pytesseract', 'cv2', 'mss', 'keyboard'
        }
        
        found_deps = external_deps.intersection(expected_deps)
        print(f"   ✅ {len(found_deps)}/{len(expected_deps)} 외부 의존성 확인")
        print(f"   📦 발견된 패키지: {', '.join(sorted(found_deps))}")
        print()
        
    def verify_config(self):
        """설정 파일 검증"""
        print("⚙️  [4/6] 설정 파일 검증...")
        
        config_file = self.root / "config.py"
        if not config_file.exists():
            self.errors.append("✗ config.py 없음")
            return
            
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                content = f.read()
                tree = ast.parse(content)
                
            # 상수 확인
            constants = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            constants[target.id] = node.value
                            
            required_constants = [
                'PROJECT_ROOT', 'DATA_DIR', 'DB_PATH', 
                'CARD_IMAGES_DIR', 'COLLECTION_JSON_PATH',
                'META_CACHE_TTL'
            ]
            
            found = 0
            for const in required_constants:
                if const in constants:
                    self.info.append(f"✓ {const} 정의됨")
                    found += 1
                else:
                    self.errors.append(f"✗ {const} 상수 없음")
                    
            print(f"   ✅ {found}/{len(required_constants)} 설정 상수 확인")
        except Exception as e:
            self.errors.append(f"✗ config.py 파싱 실패: {e}")
            
        print()
        
    def verify_data_files(self):
        """데이터 파일 검증"""
        print("💾 [5/6] 데이터 파일 검증...")
        
        data_dir = self.root / "data"
        if not data_dir.exists():
            self.warnings.append("⚠ data/ 디렉토리 없음 (첫 실행 시 생성됨)")
            print("   ⚠️  data/ 디렉토리 없음 (--setup 실행 필요)")
            print()
            return
            
        # 데이터베이스 확인
        db_path = data_dir / "cards.db"
        if db_path.exists():
            size_mb = db_path.stat().st_size / (1024 * 1024)
            self.info.append(f"✓ cards.db 존재 ({size_mb:.2f} MB)")
            print(f"   ✅ SQLite 데이터베이스: {size_mb:.2f} MB")
        else:
            self.warnings.append("⚠ cards.db 없음 (--setup 필요)")
            print("   ⚠️  cards.db 없음 (--setup 실행 필요)")
            
        # 컬렉션 파일 확인
        collection_path = data_dir / "collection.json"
        if collection_path.exists():
            with open(collection_path, 'r') as f:
                try:
                    data = json.load(f)
                    count = len(data.get('cards', []))
                    self.info.append(f"✓ collection.json 존재 ({count}장)")
                    print(f"   ✅ 컬렉션 데이터: {count}장 보유")
                except json.JSONDecodeError:
                    self.errors.append("✗ collection.json 파싱 실패")
        else:
            self.info.append("✓ collection.json 없음 (정상 - 처음 실행)")
            print("   ℹ️  collection.json 없음 (처음 실행 시 생성됨)")
            
        print()
        
    def verify_documentation(self):
        """문서 검증"""
        print("📚 [6/6] 문서 검증...")
        
        docs = {
            "README.md": "사용자 가이드",
            "DEPLOYMENT.md": "배포 가이드",
            "requirements.txt": "의존성 목록",
        }
        
        found = 0
        for doc, description in docs.items():
            doc_path = self.root / doc
            if doc_path.exists():
                size_kb = doc_path.stat().st_size / 1024
                self.info.append(f"✓ {doc} ({size_kb:.1f} KB) - {description}")
                found += 1
            else:
                self.errors.append(f"✗ {doc} 없음")
                
        print(f"   ✅ {found}/{len(docs)} 문서 확인")
        print()
        
    def print_summary(self):
        """검증 결과 요약 출력"""
        print("=" * 70)
        print("📊 검증 결과 요약")
        print("=" * 70)
        print()
        
        total = len(self.errors) + len(self.warnings) + len(self.info)
        
        if self.errors:
            print(f"❌ 오류: {len(self.errors)}개")
            for error in self.errors[:10]:  # 처음 10개만
                print(f"   {error}")
            if len(self.errors) > 10:
                print(f"   ... 외 {len(self.errors) - 10}개")
            print()
            
        if self.warnings:
            print(f"⚠️  경고: {len(self.warnings)}개")
            for warning in self.warnings[:10]:
                print(f"   {warning}")
            if len(self.warnings) > 10:
                print(f"   ... 외 {len(self.warnings) - 10}개")
            print()
            
        print(f"✅ 정상: {len(self.info)}개")
        print()
        
        # 최종 판정
        if self.errors:
            print("🔴 검증 실패: 오류를 수정해야 합니다")
            return 1
        elif self.warnings:
            print("🟡 검증 부분 통과: 경고 확인 필요")
            return 0
        else:
            print("🟢 검증 완전 통과: 프로젝트 정상")
            return 0

if __name__ == "__main__":
    project_root = os.path.dirname(os.path.abspath(__file__))
    verifier = ProjectVerifier(project_root)
    exit_code = verifier.verify_all()
    sys.exit(exit_code)
