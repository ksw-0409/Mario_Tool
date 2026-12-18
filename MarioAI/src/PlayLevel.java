import java.nio.file.Path;
import java.nio.file.Paths;

import engine.core.MarioGame;
import experiment.AgentCatalog;
import experiment.GameResultPrinter;
import experiment.LevelCorpus;

/**
 * 맵 하나를 화면에 띄워 에이전트(또는 사람)가 플레이하는 것을 본다.
 *
 * 프로젝트 루트에서 실행한다.
 *   java -cp out PlayLevel [맵 파일] [에이전트ID] [제한시간(초)]
 *   java -cp out PlayLevel levels/experiment/hard/3.txt andySloane 60
 *   java -cp out PlayLevel ../../ai_sturgeon/output/map.lvl human
 * 에이전트ID가 human이면 직접 플레이한다: 방향키 이동, A 달리기, S 점프.
 */
public class PlayLevel {

    private static final String DEFAULT_LEVEL = "levels/experiment/easy/1.txt";
    private static final String DEFAULT_AGENT = "robinBaumgarten";
    private static final int DEFAULT_TIMER_SECONDS = 20;
    private static final int HUMAN_TIMER_SECONDS = 200;

    public static void main(String[] args) throws Exception {
        Path levelFile = Paths.get(args.length > 0 ? args[0] : DEFAULT_LEVEL);
        String agentId = args.length > 1 ? args[1] : DEFAULT_AGENT;
        boolean human = agentId.equals("human");
        int timerSeconds = args.length > 2 ? Integer.parseInt(args[2])
                : human ? HUMAN_TIMER_SECONDS : DEFAULT_TIMER_SECONDS;

        String level = LevelCorpus.readLevel(levelFile);
        MarioGame game = new MarioGame();
        if (human) {
            GameResultPrinter.print(game.playGame(level, timerSeconds, 0), timerSeconds);
        } else {
            GameResultPrinter.print(game.runGame(AgentCatalog.find(agentId).newInstance(), level, timerSeconds, 0, true),
                    timerSeconds);
        }
    }
}
