package experiment;

import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * ExperimentRunner 명령줄 옵션. 옵션을 주지 않으면 이전 실험과 같은 설정으로 돈다.
 * 경로는 프로젝트 루트(C:\Myproject\Mario_tool\MarioAI)에서 실행한다고 보고 정한다.
 */
public final class ExperimentOptions {

    public static final String USAGE = String.join(System.lineSeparator(),
            "사용법: java -cp out experiment.ExperimentRunner [옵션]",
            "",
            "  --levels <경로>      레벨 폴더 또는 맵 파일 하나 (기본: levels/experiment)",
            "                       하위 폴더가 있으면 각 폴더를 난이도로 본다. .txt와 .lvl을 읽는다.",
            "  --tiers <a,b,...>    쓸 하위 폴더 (기본: 맵이 든 하위 폴더 전부, easy,medium,hard 순서 우선)",
            "  --agents <a,b,...>   에이전트 ID, 또는 all (기본: robinBaumgarten,trondEllingsen,andySloane,michal)",
            "  --trials <n>         레벨x에이전트마다 반복 횟수 (기본: 1)",
            "  --time <초>          한 판 제한시간, 게임 안 시간 (기본: 60)",
            "  --mario <0|1|2>      시작 상태 0=작은, 1=큰, 2=불꽃 (기본: 0)",
            "  --out <폴더>         결과 CSV 폴더 (기본: experiments/experiment)",
            "  --list-agents        에이전트 목록을 보여 주고 끝낸다",
            "  --help               이 도움말");

    public Path levels = Paths.get("levels/experiment");
    public List<String> tiers = new ArrayList<>();
    public List<String> agents = new ArrayList<>(AgentCatalog.DEFAULT_IDS);
    public int trials = 1;
    public int timerSeconds = 60;
    public int marioState = 0;
    public Path outputDir = Paths.get("experiments/experiment");
    public boolean listAgents = false;
    public boolean help = false;

    public Path detailCsv() {
        return outputDir.resolve("results_detail.csv");
    }

    public Path summaryCsv() {
        return outputDir.resolve("results_summary.csv");
    }

    public static ExperimentOptions parse(String[] args) {
        ExperimentOptions o = new ExperimentOptions();
        for (int i = 0; i < args.length; i++) {
            String arg = args[i];
            switch (arg) {
                case "--levels":
                    o.levels = Paths.get(value(args, ++i, arg));
                    break;
                case "--tiers":
                    o.tiers = list(value(args, ++i, arg));
                    break;
                case "--agents":
                    o.agents = list(value(args, ++i, arg));
                    break;
                case "--trials":
                    o.trials = positiveInt(value(args, ++i, arg), arg);
                    break;
                case "--time":
                    o.timerSeconds = positiveInt(value(args, ++i, arg), arg);
                    break;
                case "--mario":
                    o.marioState = Integer.parseInt(value(args, ++i, arg));
                    if (o.marioState < 0 || o.marioState > 2) {
                        throw new IllegalArgumentException("--mario 는 0, 1, 2 중 하나");
                    }
                    break;
                case "--out":
                    o.outputDir = Paths.get(value(args, ++i, arg));
                    break;
                case "--list-agents":
                    o.listAgents = true;
                    break;
                case "--help":
                case "-h":
                    o.help = true;
                    break;
                default:
                    throw new IllegalArgumentException("알 수 없는 옵션: " + arg);
            }
        }
        return o;
    }

    private static String value(String[] args, int i, String option) {
        if (i >= args.length) {
            throw new IllegalArgumentException(option + " 뒤에 값이 필요함");
        }
        return args[i];
    }

    private static List<String> list(String value) {
        List<String> result = new ArrayList<>();
        for (String s : Arrays.asList(value.split(","))) {
            if (!s.trim().isEmpty()) {
                result.add(s.trim());
            }
        }
        return result;
    }

    private static int positiveInt(String value, String option) {
        int n = Integer.parseInt(value);
        if (n < 1) {
            throw new IllegalArgumentException(option + " 는 1 이상");
        }
        return n;
    }
}
