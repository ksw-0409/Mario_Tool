package experiment;

import engine.core.MarioResult;
import engine.helper.GameStatus;

/** 시도(trial) 한 번의 측정값. */
public final class TrialRecord {
    public final String tier;
    public final String levelId;
    public final String agentId;
    public final int trial;
    public final boolean success;
    public final float completionPercentage;
    /** 클리어한 경우에만 값이 있다. */
    public final Float clearTimeSeconds;
    public final int numJumps;

    private TrialRecord(String tier, String levelId, String agentId, int trial, boolean success,
            float completionPercentage, Float clearTimeSeconds, int numJumps) {
        this.tier = tier;
        this.levelId = levelId;
        this.agentId = agentId;
        this.trial = trial;
        this.success = success;
        this.completionPercentage = completionPercentage;
        this.clearTimeSeconds = clearTimeSeconds;
        this.numJumps = numJumps;
    }

    /** 게임이 끝까지 돈 시도. */
    public static TrialRecord fromResult(String tier, String levelId, String agentId, int trial,
            MarioResult result, int timerSeconds) {
        boolean success = result.getGameStatus() == GameStatus.WIN;
        Float clearTime = success ? timerSeconds - result.getRemainingTime() / 1000.0f : null;
        return new TrialRecord(tier, levelId, agentId, trial, success,
                result.getCompletionPercentage(), clearTime, result.getNumJumps());
    }

    /** 저장된 CSV에서 다시 읽을 때 쓴다. */
    static TrialRecord of(String tier, String levelId, String agentId, int trial, boolean success,
            float completionPercentage, Float clearTimeSeconds, int numJumps) {
        return new TrialRecord(tier, levelId, agentId, trial, success, completionPercentage, clearTimeSeconds,
                numJumps);
    }

    /** 에이전트가 예외를 던진 시도. 실패, 완료율 0으로 기록한다. */
    public static TrialRecord failed(String tier, String levelId, String agentId, int trial) {
        return new TrialRecord(tier, levelId, agentId, trial, false, 0f, null, 0);
    }
}
