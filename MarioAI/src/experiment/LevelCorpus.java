package experiment;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 실험할 레벨 파일을 찾고 읽는다.
 *
 * 레벨 폴더 구조는 세 가지를 받는다.
 * 1) 난이도 하위 폴더: levels/experiment/easy, medium, hard ...
 * 2) 맵 파일이 바로 들어 있는 폴더: 폴더 이름이 난이도 이름이 된다.
 * 3) 맵 파일 하나: 부모 폴더 이름이 난이도 이름이 된다.
 *
 * 맵 파일은 .txt(이 프레임워크 형식)와 .lvl(Sturgeon 생성기 출력)을 읽는다.
 */
public final class LevelCorpus {

    /** 하위 폴더를 자동으로 찾을 때 이 이름들을 먼저, 이 순서로 둔다. */
    private static final List<String> PREFERRED_TIER_ORDER = List.of("easy", "medium", "hard");

    private static final String LEVEL_GLOB = "*.{txt,lvl}";
    private static final Pattern NUMBERED_FILE = Pattern.compile("(\\d+)\\.(txt|lvl)");

    /** 난이도 하나와 그 안의 레벨 파일들. */
    public static final class Tier {
        public final String name;
        public final List<Path> levelFiles;

        Tier(String name, List<Path> levelFiles) {
            this.name = name;
            this.levelFiles = levelFiles;
        }
    }

    private LevelCorpus() {
    }

    /**
     * @param root      레벨 폴더 또는 맵 파일 하나
     * @param tierNames 쓸 하위 폴더 이름. 비어 있으면 자동으로 찾는다.
     */
    public static List<Tier> load(Path root, List<String> tierNames) throws IOException {
        List<Tier> tiers = new ArrayList<>();
        if (Files.isRegularFile(root)) {
            tiers.add(new Tier(folderName(root.toAbsolutePath().getParent()), List.of(root)));
            return tiers;
        }

        List<String> names = tierNames.isEmpty() ? findTierFolders(root) : tierNames;
        if (names.isEmpty()) {
            tiers.add(new Tier(folderName(root.toAbsolutePath()), listLevelFiles(root)));
            return tiers;
        }
        for (String name : names) {
            tiers.add(new Tier(name, listLevelFiles(root.resolve(name))));
        }
        return tiers;
    }

    /** 맵 파일을 읽어 엔진 형식으로 바꾼다. VGLC 시작/도착 기호 {, }를 엔진 기호 M, F로 바꾼다. */
    public static String readLevel(Path file) throws IOException {
        return new String(Files.readAllBytes(file), StandardCharsets.UTF_8)
                .replace('{', 'M').replace('}', 'F');
    }

    /** 파일 이름에서 확장자를 뺀 것을 레벨 ID로 쓴다. (예: 3.txt -> 3) */
    public static String levelId(Path file) {
        String fileName = file.getFileName().toString();
        int dot = fileName.lastIndexOf('.');
        return dot >= 0 ? fileName.substring(0, dot) : fileName;
    }

    /** 맵 파일이 든 하위 폴더 이름들. easy, medium, hard를 먼저, 나머지는 이름순. */
    private static List<String> findTierFolders(Path root) throws IOException {
        List<String> found = new ArrayList<>();
        if (!Files.isDirectory(root)) {
            return found;
        }
        try (DirectoryStream<Path> stream = Files.newDirectoryStream(root, Files::isDirectory)) {
            for (Path dir : stream) {
                if (!listLevelFiles(dir).isEmpty()) {
                    found.add(dir.getFileName().toString());
                }
            }
        }
        found.sort(Comparator.comparingInt(LevelCorpus::preferredRank).thenComparing(Comparator.naturalOrder()));
        return found;
    }

    private static int preferredRank(String tierName) {
        int i = PREFERRED_TIER_ORDER.indexOf(tierName);
        return i >= 0 ? i : PREFERRED_TIER_ORDER.size();
    }

    /** 폴더 안의 맵 파일을 파일 이름 속 숫자 순으로 정렬해 돌려준다. (문자열 정렬이면 10이 2보다 앞에 온다) */
    private static List<Path> listLevelFiles(Path dir) throws IOException {
        List<Path> result = new ArrayList<>();
        if (!Files.isDirectory(dir)) {
            return result;
        }
        try (DirectoryStream<Path> stream = Files.newDirectoryStream(dir, LEVEL_GLOB)) {
            for (Path p : stream) {
                result.add(p);
            }
        }
        result.sort(Comparator.comparingInt(LevelCorpus::levelNumber)
                .thenComparing(p -> p.getFileName().toString()));
        return result;
    }

    /** N.txt / N.lvl 에서 N을 꺼낸다. 숫자 이름이 아니면 맨 뒤로 보낸다. */
    private static int levelNumber(Path path) {
        Matcher m = NUMBERED_FILE.matcher(path.getFileName().toString());
        return m.matches() ? Integer.parseInt(m.group(1)) : Integer.MAX_VALUE;
    }

    private static String folderName(Path dir) {
        Path name = dir == null ? null : dir.getFileName();
        return name == null ? "levels" : name.toString();
    }
}
