package experiment;

import java.io.OutputStream;
import java.io.PrintStream;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import engine.core.MarioAgent;
import engine.core.MarioGame;
import engine.core.MarioResult;

/**
 * 동적 검증: 레벨 폴더의 맵을 에이전트들이 화면 없이 플레이하고 클리어율을 CSV로 남긴다.
 *
 * 프로젝트 루트에서 실행한다.
 *   java -cp out experiment.ExperimentRunner                     (이전 실험과 같은 설정)
 *   java -cp out experiment.ExperimentRunner --levels <맵 폴더> --agents all --trials 3
 * 옵션 전체는 --help 또는 ExperimentOptions.USAGE.
 */
public final class ExperimentRunner {

    /** 시도 중 엔진과 에이전트가 콘솔에 찍는 출력을 버리는 스트림. */
    private static final PrintStream DISCARD = new PrintStream(OutputStream.nullOutputStream());

    private ExperimentRunner() {
    }

    public static void main(String[] args) throws Exception {
        ExperimentOptions options;
        try {
            options = ExperimentOptions.parse(args);
        } catch (IllegalArgumentException e) {
            System.err.println(e.getMessage());
            System.err.println(ExperimentOptions.USAGE);
            System.exit(2);
            return;
        }
        if (options.help) {
            System.out.println(ExperimentOptions.USAGE);
            return;
        }
        if (options.listAgents) {
            printAgentList(System.out);
            return;
        }
        run(options);
    }

    public static List<TrialRecord> run(ExperimentOptions options) throws Exception {
        PrintStream console = System.out;
        PrintStream consoleErr = System.err;

        List<AgentCatalog.Entry> agents = new ArrayList<>();
        for (AgentCatalog.Entry agent : AgentCatalog.resolve(options.agents)) {
            if (agent.isHumanControlled()) {
                console.println("Skipping " + agent.className + ": requires keyboard input, not usable headless.");
                continue;
            }
            agents.add(agent);
        }

        List<LevelCorpus.Tier> tiers = LevelCorpus.load(options.levels, options.tiers);
        int totalLevels = 0;
        for (LevelCorpus.Tier tier : tiers) {
            totalLevels += tier.levelFiles.size();
        }
        int totalTrials = totalLevels * agents.size() * options.trials;
        int doneTrials = 0;

        MarioGame game = new MarioGame();
        List<TrialRecord> records = new ArrayList<>();

        for (LevelCorpus.Tier tier : tiers) {
            for (Path levelFile : tier.levelFiles) {
                String levelId = LevelCorpus.levelId(levelFile);
                String level = LevelCorpus.readLevel(levelFile);

                for (AgentCatalog.Entry agent : agents) {
                    for (int trial = 1; trial <= options.trials; trial++) {
                        records.add(playOnce(game, agent, level, options, tier.name, levelId, trial,
                                console, consoleErr));
                        doneTrials++;
                    }
                    console.println(tier.name + " " + levelId + " / " + agent.id
                            + " done (" + doneTrials + "/" + totalTrials + ")");
                }
            }
        }

        ResultCsvWriter.writeDetail(records, options.detailCsv());
        ResultCsvWriter.writeSummary(records, options.summaryCsv());
        ResultGraphWriter.writeAll(records, options.outputDir);
        printFinalSummary(console, records, options.detailCsv(), options.summaryCsv());
        return records;
    }

    /** 한 판을 헤드리스(화면 없음), 최대 속도로 끝까지 돌린다. 예외가 나도 배치는 계속한다. */
    private static TrialRecord playOnce(MarioGame game, AgentCatalog.Entry agentEntry, String level,
            ExperimentOptions options, String tier, String levelId, int trial,
            PrintStream console, PrintStream consoleErr) throws ReflectiveOperationException {
        MarioAgent agent = agentEntry.newInstance();
        System.setOut(DISCARD);
        System.setErr(DISCARD);
        try {
            MarioResult result = game.runGame(agent, level, options.timerSeconds, options.marioState, false, 0);
            return TrialRecord.fromResult(tier, levelId, agentEntry.id, trial, result, options.timerSeconds);
        } catch (Throwable t) {
            return TrialRecord.failed(tier, levelId, agentEntry.id, trial);
        } finally {
            System.setOut(console);
            System.setErr(consoleErr);
        }
    }

    private static void printFinalSummary(PrintStream out, List<TrialRecord> records, Path detailCsv,
            Path summaryCsv) {
        int total = records.size();
        long wins = records.stream().filter(r -> r.success).count();
        double winRate = total == 0 ? 0.0 : (double) wins / total;

        out.println("----------------------------------------------------------------");
        out.println("Experiment complete: " + total + " trials, overall win rate = "
                + String.format("%.1f%%", winRate * 100));
        out.println("Detail CSV:  " + detailCsv.toAbsolutePath());
        out.println("Summary CSV: " + summaryCsv.toAbsolutePath());
        out.println("Graphs:      " + summaryCsv.toAbsolutePath().getParent() + " (" + ResultGraphWriter.SUCCESS_RATE_PNG
                + ", " + ResultGraphWriter.COMPLETION_PNG + ", " + ResultGraphWriter.CLEAR_TIME_PNG + ")");
        out.println("----------------------------------------------------------------");
    }

    private static void printAgentList(PrintStream out) {
        out.println("에이전트 ID            방식");
        for (AgentCatalog.Entry e : AgentCatalog.all()) {
            out.println(String.format("  %-20s %s", e.id, e.approach));
        }
        out.println("기본: " + String.join(",", AgentCatalog.DEFAULT_IDS) + "   all: human을 뺀 전부");
    }
}
