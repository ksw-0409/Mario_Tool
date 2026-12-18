package experiment;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 시도 결과를 CSV 두 개로 저장한다.
 * - 상세 CSV: 시도 1건당 1행
 * - 요약 CSV: (난이도, 레벨, 에이전트)별 → (난이도, 에이전트)별 → 에이전트별 순서로 집계
 */
public final class ResultCsvWriter {

    private static final String ALL = "전체";

    private static final String[] DETAIL_HEADER = {
            "레벨ID", "난이도", "에이전트ID", "시도", "성공여부", "완료율", "클리어시간(초)", "점프횟수"
    };

    private static final String[] SUMMARY_HEADER = {
            "레벨ID", "난이도", "에이전트ID", "시도횟수", "성공횟수", "성공률",
            "평균완료율", "평균클리어시간(초)", "평균점프횟수"
    };

    private ResultCsvWriter() {
    }

    public static void writeDetail(List<TrialRecord> records, Path outputPath) throws IOException {
        List<String[]> rows = new ArrayList<>();
        for (TrialRecord r : records) {
            rows.add(new String[] {
                    csv(r.levelId), csv(r.tier), csv(r.agentId), Integer.toString(r.trial),
                    Boolean.toString(r.success), Float.toString(r.completionPercentage),
                    r.clearTimeSeconds == null ? "" : Float.toString(r.clearTimeSeconds),
                    Integer.toString(r.numJumps)
            });
        }
        write(outputPath, DETAIL_HEADER, rows);
    }

    /**
     * 집계 단계별 레벨ID/난이도 칸:
     * 1) (난이도, 레벨, 에이전트): 실제 레벨 번호 / 난이도
     * 2) (난이도, 에이전트): "전체" / 난이도
     * 3) 에이전트: "전체" / "전체"
     */
    public static void writeSummary(List<TrialRecord> records, Path outputPath) throws IOException {
        Map<String, List<TrialRecord>> byTierLevelAgent = new LinkedHashMap<>();
        Map<String, List<TrialRecord>> byTierAgent = new LinkedHashMap<>();
        Map<String, List<TrialRecord>> byAgent = new LinkedHashMap<>();
        for (TrialRecord r : records) {
            byTierLevelAgent.computeIfAbsent(r.tier + "|" + r.levelId + "|" + r.agentId, k -> new ArrayList<>()).add(r);
            byTierAgent.computeIfAbsent(r.tier + "|" + r.agentId, k -> new ArrayList<>()).add(r);
            byAgent.computeIfAbsent(r.agentId, k -> new ArrayList<>()).add(r);
        }

        List<String[]> rows = new ArrayList<>();
        for (List<TrialRecord> group : byTierLevelAgent.values()) {
            TrialRecord first = group.get(0);
            rows.add(summaryRow(first.levelId, first.tier, first.agentId, group));
        }
        for (List<TrialRecord> group : byTierAgent.values()) {
            TrialRecord first = group.get(0);
            rows.add(summaryRow(ALL, first.tier, first.agentId, group));
        }
        for (Map.Entry<String, List<TrialRecord>> entry : byAgent.entrySet()) {
            rows.add(summaryRow(ALL, ALL, entry.getKey(), entry.getValue()));
        }
        write(outputPath, SUMMARY_HEADER, rows);
    }

    /** 평균클리어시간과 평균점프횟수는 클리어한 시도만, 평균완료율은 모든 시도로 계산한다. */
    private static String[] summaryRow(String levelId, String tier, String agentId, List<TrialRecord> group) {
        int numTrials = group.size();
        int numWins = 0;
        double sumClearSeconds = 0;
        double sumCompletion = 0;
        double sumJumps = 0;
        for (TrialRecord r : group) {
            if (r.success) {
                numWins++;
                sumClearSeconds += r.clearTimeSeconds;
                sumJumps += r.numJumps;
            }
            sumCompletion += r.completionPercentage;
        }

        return new String[] {
                csv(levelId), csv(tier), csv(agentId),
                Integer.toString(numTrials), Integer.toString(numWins),
                Double.toString((double) numWins / numTrials),
                Double.toString(sumCompletion / numTrials),
                numWins > 0 ? Double.toString(sumClearSeconds / numWins) : "",
                numWins > 0 ? Double.toString(sumJumps / numWins) : ""
        };
    }

    private static void write(Path outputPath, String[] header, List<String[]> rows) throws IOException {
        Files.createDirectories(outputPath.toAbsolutePath().getParent());
        try (BufferedWriter writer = Files.newBufferedWriter(outputPath)) {
            writer.write(String.join(",", header));
            writer.newLine();
            for (String[] row : rows) {
                writer.write(String.join(",", row));
                writer.newLine();
            }
        }
    }

    /** 쉼표/따옴표/줄바꿈이 있는 값은 큰따옴표로 감싼다. */
    private static String csv(String value) {
        if (value == null) {
            return "";
        }
        if (value.contains(",") || value.contains("\"") || value.contains("\n")) {
            return "\"" + value.replace("\"", "\"\"") + "\"";
        }
        return value;
    }
}
