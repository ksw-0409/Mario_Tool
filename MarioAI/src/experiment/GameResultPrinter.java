package experiment;

import engine.core.MarioResult;
import engine.helper.GameStatus;

/** PlayLevel, GenerateLevel이 한 판의 결과를 콘솔에 찍을 때 쓴다. */
public final class GameResultPrinter {

    private GameResultPrinter() {
    }

    public static void print(MarioResult result, int timerSeconds) {
        String clearTime = result.getGameStatus() == GameStatus.WIN
                ? (timerSeconds - result.getRemainingTime() / 1000f) + " sec"
                : "N/A (not cleared)";
        System.out.println("****************************************************************");
        System.out.println("Game Status: " + result.getGameStatus().toString() +
                " Percentage Completion: " + result.getCompletionPercentage());
        System.out.println("Lives: " + result.getCurrentLives() + " Coins: " + result.getCurrentCoins() +
                " Clear Time: " + clearTime);
        System.out.println("Mario State: " + result.getMarioMode() +
                " (Mushrooms: " + result.getNumCollectedMushrooms() +
                " Fire Flowers: " + result.getNumCollectedFireflower() + ")");
        System.out.println("Total Kills: " + result.getKillsTotal() + " (Stomps: " + result.getKillsByStomp() +
                " Fireballs: " + result.getKillsByFire() + " Shells: " + result.getKillsByShell() +
                " Falls: " + result.getKillsByFall() + ")");
        System.out.println("Bricks: " + result.getNumDestroyedBricks() + " Jumps: " + result.getNumJumps() +
                " Max X Jump: " + result.getMaxXJump() + " Max Air Time: " + result.getMaxJumpAirTime());
        System.out.println("****************************************************************");
    }
}
