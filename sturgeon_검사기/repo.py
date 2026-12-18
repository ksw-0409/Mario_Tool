r"""맵 생성기 저장소(ai_sturgeon) 위치. 맵을 만들 때(make_maps.py)와 테스트에서만 쓴다.

검사(check_maps.py)는 저장소 없이 맵 파일과 설정 파일만으로 돌아간다.
위치는 환경 변수 STURGEON_REPO, 없으면 이 폴더에서 위로 올라가며 처음 만나는 ai_sturgeon 폴더다
(예: C:\Myproject\Mario_tool\sturgeon_검사기 -> C:\Myproject\ai_sturgeon).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_repo():
    folder = os.path.dirname(HERE)
    while True:
        found = os.path.join(folder, 'ai_sturgeon')
        if os.path.exists(os.path.join(found, 'app.py')):
            return found
        parent = os.path.dirname(folder)
        if parent == folder:
            return os.path.join(os.path.dirname(HERE), 'ai_sturgeon')
        folder = parent


REPO = os.environ.get('STURGEON_REPO') or _find_repo()


def use_repo(path=None):
    """저장소의 모듈(app, generate, sturgeon_core)을 불러올 수 있게 한다. 저장소 경로를 돌려준다."""
    path = os.path.abspath(path or REPO)
    if not os.path.exists(os.path.join(path, 'app.py')):
        sys.exit('맵 생성기 저장소를 찾지 못했습니다: %s\n--repo 옵션이나 STURGEON_REPO 환경 변수로 위치를 알려 주세요.' % path)
    if path not in sys.path:
        sys.path.insert(0, path)
    return path
