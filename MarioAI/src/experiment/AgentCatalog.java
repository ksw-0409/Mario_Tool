package experiment;

import java.awt.event.KeyAdapter;
import java.util.ArrayList;
import java.util.List;

import engine.core.MarioAgent;

/**
 * src/agents 아래의 모든 에이전트 목록.
 *
 * 실험에서는 짧은 ID(예: robinBaumgarten)로 에이전트를 고른다.
 * 성능이 낮은 에이전트도 난이도별 실험에 쓰기 위해 모두 등록해 둔다.
 * 에이전트별 실측 클리어율은 experiments/README.md에 적는다.
 */
public final class AgentCatalog {

    /** 에이전트 하나의 정보. */
    public static final class Entry {
        public final String id;
        public final String className;
        public final String approach;

        private Entry(String id, String approach) {
            this.id = id;
            this.className = "agents." + id + ".Agent";
            this.approach = approach;
        }

        /** 시도마다 새 인스턴스를 만들어 이전 시도의 상태가 남지 않게 한다. */
        public MarioAgent newInstance() throws ReflectiveOperationException {
            return (MarioAgent) Class.forName(className).getDeclaredConstructor().newInstance();
        }

        /** 키보드 입력이 필요한 에이전트(human)는 화면 없이 돌릴 수 없다. */
        public boolean isHumanControlled() throws ClassNotFoundException {
            return KeyAdapter.class.isAssignableFrom(Class.forName(className));
        }
    }

    private static final List<Entry> ALL = List.of(
            new Entry("robinBaumgarten", "A* 탐색 (전방 모델로 미래를 시뮬레이션)"),
            new Entry("andySloane", "휴리스틱 탐색 (자체 물리 시뮬레이터)"),
            new Entry("spencerSchumann", "이동 계획 (자체 물리 시뮬레이터)"),
            new Entry("trondEllingsen", "규칙 기반 + 국소 판단 (적/구멍/벽 앞에서 점프)"),
            new Entry("glennHartmann", "규칙 기반 (적/구멍 감지 후 점프)"),
            new Entry("sergeyPolikarpov", "신경망 (실행 중 학습, 무작위 초기화)"),
            new Entry("michal", "상태 기계 규칙 (전진/후진/점프)"),
            new Entry("sergeyKarakovskiy", "오른쪽으로 달리며 가능할 때마다 점프"),
            new Entry("random", "무작위 행동 (오른쪽 이동 비중이 큼)"),
            new Entry("doNothing", "아무것도 하지 않음 (하한 기준선)"),
            new Entry("human", "키보드 조작 (PlayLevel 전용, 실험에서는 제외)"));

    /** 이전 실험(experiments/experiment)에서 쓴 기본 에이전트 4개. */
    public static final List<String> DEFAULT_IDS = List.of(
            "robinBaumgarten", "trondEllingsen", "andySloane", "michal");

    private AgentCatalog() {
    }

    public static List<Entry> all() {
        return ALL;
    }

    /**
     * 짧은 ID 또는 전체 클래스 이름(agents.xxx.Agent)으로 에이전트를 찾는다.
     * "all"은 화면 없이 돌릴 수 있는 모든 에이전트를 뜻한다.
     */
    public static List<Entry> resolve(List<String> names) throws ClassNotFoundException {
        List<Entry> result = new ArrayList<>();
        for (String name : names) {
            if (name.equals("all")) {
                for (Entry e : ALL) {
                    if (!e.isHumanControlled()) {
                        result.add(e);
                    }
                }
            } else {
                result.add(find(name));
            }
        }
        return result;
    }

    public static Entry find(String name) {
        String id = name;
        if (id.startsWith("agents.")) {
            id = id.substring("agents.".length());
        }
        if (id.endsWith(".Agent")) {
            id = id.substring(0, id.length() - ".Agent".length());
        }
        for (Entry e : ALL) {
            if (e.id.equals(id)) {
                return e;
            }
        }
        throw new IllegalArgumentException("알 수 없는 에이전트: " + name + " (목록: --list-agents)");
    }
}
