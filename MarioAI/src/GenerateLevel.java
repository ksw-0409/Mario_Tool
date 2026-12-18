import engine.core.MarioGame;
import engine.core.MarioLevelGenerator;
import engine.core.MarioLevelModel;
import engine.core.MarioTimer;
import experiment.GameResultPrinter;

/**
 * 프레임워크에 들어 있는 레벨 생성기(levelGenerators/*)로 맵을 만들고 에이전트가 플레이하는 것을 본다.
 * 이미 만들어진 맵 파일(Sturgeon 출력 등)을 보려면 PlayLevel을 쓴다.
 */
public class GenerateLevel {

    public static void main(String[] args) {
        MarioLevelGenerator generator = new levelGenerators.notch.LevelGenerator();
        String level = generator.getGeneratedLevel(new MarioLevelModel(150, 16), new MarioTimer(5 * 60 * 60 * 1000));

        int timerSeconds = 20;
        MarioGame game = new MarioGame();
        GameResultPrinter.print(game.runGame(new agents.robinBaumgarten.Agent(), level, timerSeconds, 0, true),
                timerSeconds);
    }
}
