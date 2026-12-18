package experiment;

import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Font;
import java.awt.FontMetrics;
import java.awt.Graphics2D;
import java.awt.GraphicsEnvironment;
import java.awt.RenderingHints;
import java.awt.geom.AffineTransform;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

import javax.imageio.ImageIO;

/**
 * 실험 결과를 그래프 PNG 3장으로 저장한다. 세 그래프 모두 가로축은 에이전트, 막대는 난이도(+전체)다.
 * 논문 그림(figure) 형식: 그림 안에 제목을 넣지 않고(캡션은 본문에서 단다) 세로축 이름으로 지표를 밝힌다.
 *   graph_clear_time.png   평균 클리어 시간(초)   클리어한 판만 평균
 *   graph_completion.png   평균 클리어율(완료율)  모든 판 평균, 맵 끝까지 간 거리 비율
 *   graph_success_rate.png 성공률                클리어한 판 / 전체 판
 * 값은 요약 CSV와 같은 방식으로 계산한다.
 *
 * 이미 있는 결과로 그래프만 다시 그릴 때:
 *   java -cp out experiment.ResultGraphWriter experiments/experiment/results_detail.csv [그래프 폴더]
 */
public final class ResultGraphWriter {

    public static final String CLEAR_TIME_PNG = "graph_clear_time.png";
    public static final String COMPLETION_PNG = "graph_completion.png";
    public static final String SUCCESS_RATE_PNG = "graph_success_rate.png";

    private static final String ALL = "전체";

    // 난이도 막대 색: 흑백 인쇄에서도 명암으로 구분되는 차분한 색, "전체"는 회색
    private static final Color[] TIER_COLORS = {
            new Color(0x4c72b0), new Color(0xdd8452), new Color(0x55a868), new Color(0xc44e52),
            new Color(0x8172b3), new Color(0x937860), new Color(0xda8bc3), new Color(0xccb974) };
    private static final Color ALL_COLOR = new Color(0x8c8c8c);
    private static final Color TEXT = Color.BLACK;
    private static final Color GRID = new Color(0xdddddd);

    private static final int SCALE = 3; // 고해상도 저장(논문 삽입용)
    private static final int BAR_WIDTH = 22;
    private static final int BAR_GAP = 0;
    private static final int GROUP_PADDING = 34;
    private static final int LEFT = 92, RIGHT = 16, TOP = 48, BOTTOM = 62;
    private static final int PLOT_HEIGHT = 380;

    // 글자 크기(pt)
    private static final int AXIS_LABEL_SIZE = 18;
    private static final int TICK_SIZE = 16;
    private static final int LEGEND_SIZE = 16;
    private static final int AGENT_SIZE = 16;

    private static final String FONT_NAME = pickFont();

    private ResultGraphWriter() {
    }

    public static void main(String[] args) throws IOException {
        if (args.length < 1) {
            System.err.println("사용법: java -cp out experiment.ResultGraphWriter <results_detail.csv> [그래프 폴더]");
            System.exit(2);
        }
        Path detailCsv = Paths.get(args[0]);
        Path outDir = args.length > 1 ? Paths.get(args[1]) : detailCsv.toAbsolutePath().getParent();
        List<TrialRecord> records = readDetailCsv(detailCsv);
        writeAll(records, outDir);
        System.out.println("그래프 저장: " + outDir.toAbsolutePath());
    }

    /** 세 그래프를 outDir에 저장한다. */
    public static void writeAll(List<TrialRecord> records, Path outDir) throws IOException {
        Files.createDirectories(outDir.toAbsolutePath());
        Stats stats = new Stats(records);
        write(stats, outDir.resolve(SUCCESS_RATE_PNG), "성공률 (%)", 1.0, true,
                g -> g.trials == 0 ? null : (double) g.wins / g.trials);
        write(stats, outDir.resolve(COMPLETION_PNG), "평균 클리어율 (%)", 1.0, true,
                g -> g.trials == 0 ? null : g.sumCompletion / g.trials);
        write(stats, outDir.resolve(CLEAR_TIME_PNG), "평균 클리어 시간 (s)", 0, false,
                g -> g.wins == 0 ? null : g.sumClearSeconds / g.wins);
    }

    // ---------------------------------------------------------------- 집계

    private static final class Group {
        int trials;
        int wins;
        double sumCompletion;
        double sumClearSeconds;

        void add(TrialRecord r) {
            trials++;
            sumCompletion += r.completionPercentage;
            if (r.success) {
                wins++;
                sumClearSeconds += r.clearTimeSeconds;
            }
        }
    }

    /** (에이전트, 난이도)별 집계. 난이도 목록 끝에 "전체"가 붙는다(난이도가 둘 이상일 때). */
    private static final class Stats {
        final List<String> agents = new ArrayList<>();
        final List<String> tiers = new ArrayList<>();
        final Map<String, Group> groups = new LinkedHashMap<>();

        Stats(List<TrialRecord> records) {
            LinkedHashSet<String> agentSet = new LinkedHashSet<>();
            LinkedHashSet<String> tierSet = new LinkedHashSet<>();
            for (TrialRecord r : records) {
                agentSet.add(r.agentId);
                tierSet.add(r.tier);
                group(r.agentId, r.tier).add(r);
                group(r.agentId, ALL).add(r);
            }
            agents.addAll(agentSet);
            tiers.addAll(tierSet);
            if (tiers.size() > TIER_COLORS.length) {
                tiers.clear(); // 색이 모자라면 난이도를 나누지 않고 전체만 그린다
            }
            if (tiers.size() != 1) {
                tiers.add(ALL);
            }
        }

        Group group(String agent, String tier) {
            return groups.computeIfAbsent(agent + "|" + tier, k -> new Group());
        }
    }

    // ---------------------------------------------------------------- 그리기

    private static void write(Stats stats, Path file, String yLabel, double fixedMax, boolean percent,
            Function<Group, Double> value) throws IOException {
        int bars = stats.tiers.size();
        int barsWidth = bars * BAR_WIDTH + (bars - 1) * BAR_GAP;
        int plotWidth = Math.max(stats.agents.size() * (barsWidth + GROUP_PADDING), 560);
        int groupWidth = plotWidth / Math.max(stats.agents.size(), 1);
        int width = LEFT + plotWidth + RIGHT;
        int height = TOP + PLOT_HEIGHT + BOTTOM;

        double max = fixedMax;
        if (max <= 0) {
            for (String agent : stats.agents) {
                for (String tier : stats.tiers) {
                    Double v = value.apply(stats.group(agent, tier));
                    if (v != null) {
                        max = Math.max(max, v);
                    }
                }
            }
        }
        double step = niceStep(max / 5);
        int ticks = (int) Math.max(1, Math.ceil(max / step - 1e-9));
        max = ticks * step;

        BufferedImage image = new BufferedImage(width * SCALE, height * SCALE, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = image.createGraphics();
        g.scale(SCALE, SCALE);
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_TEXT_ANTIALIASING, RenderingHints.VALUE_TEXT_ANTIALIAS_ON);
        g.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, RenderingHints.VALUE_STROKE_PURE);
        g.setColor(Color.WHITE);
        g.fillRect(0, 0, width, height);

        int baseY = TOP + PLOT_HEIGHT;
        int right = LEFT + plotWidth;

        // 가로 보조선(옅은 점선)과 세로축 눈금
        g.setFont(font(Font.PLAIN, TICK_SIZE));
        FontMetrics fm = g.getFontMetrics();
        int maxTickWidth = 0;
        for (int i = 0; i <= ticks; i++) {
            double v = step * i;
            int y = baseY - (int) Math.round(PLOT_HEIGHT * (double) i / ticks);
            if (i > 0) {
                g.setColor(GRID);
                g.setStroke(new BasicStroke(0.8f, BasicStroke.CAP_BUTT, BasicStroke.JOIN_MITER, 10f,
                        new float[] { 4f, 3f }, 0f));
                g.drawLine(LEFT, y, right, y);
            }
            g.setColor(TEXT);
            g.setStroke(new BasicStroke(1f));
            g.drawLine(LEFT - 5, y, LEFT, y);
            String label = percent ? Long.toString(Math.round(v * 100)) : trim(v);
            maxTickWidth = Math.max(maxTickWidth, fm.stringWidth(label));
            g.drawString(label, LEFT - 9 - fm.stringWidth(label), y + fm.getAscent() / 2 - 2);
        }

        // 세로축 이름(90도 회전)
        g.setFont(font(Font.PLAIN, AXIS_LABEL_SIZE));
        fm = g.getFontMetrics();
        AffineTransform saved = g.getTransform();
        g.translate(LEFT - 9 - maxTickWidth - 12, TOP + PLOT_HEIGHT / 2.0);
        g.rotate(-Math.PI / 2);
        g.drawString(yLabel, -fm.stringWidth(yLabel) / 2, 0);
        g.setTransform(saved);

        // 막대: 색 채우기 + 검은 테두리
        for (int a = 0; a < stats.agents.size(); a++) {
            String agent = stats.agents.get(a);
            int groupX = LEFT + a * groupWidth + (groupWidth - barsWidth) / 2;
            for (int t = 0; t < bars; t++) {
                String tier = stats.tiers.get(t);
                int x = groupX + t * (BAR_WIDTH + BAR_GAP);
                Double v = value.apply(stats.group(agent, tier));
                if (v == null) {
                    continue; // 값 없음(클리어한 판 없음): 막대를 그리지 않는다
                }
                int h = (int) Math.round(PLOT_HEIGHT * Math.min(v, max) / max);
                if (h <= 0) {
                    continue;
                }
                g.setColor(tierColor(stats.tiers, t));
                g.fillRect(x, baseY - h, BAR_WIDTH, h);
                g.setColor(TEXT);
                g.setStroke(new BasicStroke(0.8f));
                g.drawRect(x, baseY - h, BAR_WIDTH, h);
            }
            // 에이전트 이름
            g.setFont(font(Font.PLAIN, AGENT_SIZE));
            g.setColor(TEXT);
            drawCentered(g, agent, groupX + barsWidth / 2, baseY + 24, groupWidth - 2);
        }

        // 축선(왼쪽, 아래)
        g.setColor(TEXT);
        g.setStroke(new BasicStroke(1.2f));
        g.drawLine(LEFT, TOP, LEFT, baseY);
        g.drawLine(LEFT, baseY, right, baseY);

        // 범례: 그림 위 오른쪽 정렬, 한 줄
        drawLegend(g, stats.tiers, right, TOP - 20);

        g.dispose();
        ImageIO.write(image, "png", file.toFile());
    }

    private static void drawLegend(Graphics2D g, List<String> tiers, int rightX, int y) {
        g.setFont(font(Font.PLAIN, LEGEND_SIZE));
        FontMetrics fm = g.getFontMetrics();
        int box = 14, textGap = 6, itemGap = 20;
        int total = 0;
        for (String tier : tiers) {
            total += box + textGap + fm.stringWidth(tier) + itemGap;
        }
        int x = rightX - (total - itemGap);
        for (int t = 0; t < tiers.size(); t++) {
            g.setColor(tierColor(tiers, t));
            g.fillRect(x, y - box + 1, box, box);
            g.setColor(TEXT);
            g.setStroke(new BasicStroke(0.8f));
            g.drawRect(x, y - box + 1, box, box);
            g.drawString(tiers.get(t), x + box + textGap, y);
            x += box + textGap + fm.stringWidth(tiers.get(t)) + itemGap;
        }
    }

    /** 이름이 길면 두 줄로 나눠 막대 묶음 아래 가운데에 쓴다. */
    private static void drawCentered(Graphics2D g, String text, int cx, int y, int maxWidth) {
        FontMetrics fm = g.getFontMetrics();
        List<String> lines = new ArrayList<>();
        if (fm.stringWidth(text) <= maxWidth) {
            lines.add(text);
        } else {
            int split = -1;
            for (int i = text.length() / 2; i > 0; i--) {
                if (Character.isUpperCase(text.charAt(i))) {
                    split = i;
                    break;
                }
            }
            if (split < 0) {
                split = text.length() / 2;
            }
            lines.add(text.substring(0, split));
            lines.add(text.substring(split));
        }
        for (int i = 0; i < lines.size(); i++) {
            String line = lines.get(i);
            g.drawString(line, cx - fm.stringWidth(line) / 2, y + i * (fm.getHeight()));
        }
    }

    private static Color tierColor(List<String> tiers, int index) {
        return tiers.get(index).equals(ALL) ? ALL_COLOR : TIER_COLORS[index];
    }

    /** 눈금 간격을 1, 2, 2.5, 5 x 10^n 중 v 이상인 가장 작은 값으로 맞춘다. */
    private static double niceStep(double v) {
        if (v <= 0) {
            return 1;
        }
        double[] steps = { 1, 2, 2.5, 5, 10 };
        double magnitude = Math.pow(10, Math.floor(Math.log10(v)));
        for (double s : steps) {
            if (s * magnitude >= v) {
                return s * magnitude;
            }
        }
        return 10 * magnitude;
    }

    private static String trim(double v) {
        return v == Math.rint(v) ? Long.toString(Math.round(v)) : String.format("%.1f", v);
    }

    private static Font font(int style, int size) {
        return new Font(FONT_NAME, style, size);
    }

    private static String pickFont() {
        List<String> available = Arrays.asList(
                GraphicsEnvironment.getLocalGraphicsEnvironment().getAvailableFontFamilyNames());
        for (String name : new String[] { "Malgun Gothic", "맑은 고딕", "Apple SD Gothic Neo", "Noto Sans CJK KR" }) {
            if (available.contains(name)) {
                return name;
            }
        }
        return Font.SANS_SERIF;
    }

    // ---------------------------------------------------------------- 상세 CSV 읽기

    /** ResultCsvWriter가 쓴 상세 CSV를 다시 읽는다. */
    static List<TrialRecord> readDetailCsv(Path detailCsv) throws IOException {
        List<String> lines = Files.readAllLines(detailCsv);
        List<TrialRecord> records = new ArrayList<>();
        for (String line : lines.subList(1, lines.size())) {
            if (line.isEmpty()) {
                continue;
            }
            String[] f = splitCsvLine(line);
            records.add(TrialRecord.of(f[1], f[0], f[2], Integer.parseInt(f[3]), Boolean.parseBoolean(f[4]),
                    Float.parseFloat(f[5]), f[6].isEmpty() ? null : Float.valueOf(f[6]),
                    f[7].isEmpty() ? 0 : Integer.parseInt(f[7])));
        }
        return records;
    }

    private static String[] splitCsvLine(String line) {
        List<String> fields = new ArrayList<>();
        StringBuilder cur = new StringBuilder();
        boolean quoted = false;
        for (int i = 0; i < line.length(); i++) {
            char c = line.charAt(i);
            if (quoted) {
                if (c == '"' && i + 1 < line.length() && line.charAt(i + 1) == '"') {
                    cur.append('"');
                    i++;
                } else if (c == '"') {
                    quoted = false;
                } else {
                    cur.append(c);
                }
            } else if (c == '"') {
                quoted = true;
            } else if (c == ',') {
                fields.add(cur.toString());
                cur.setLength(0);
            } else {
                cur.append(c);
            }
        }
        fields.add(cur.toString());
        return fields.toArray(new String[0]);
    }
}
