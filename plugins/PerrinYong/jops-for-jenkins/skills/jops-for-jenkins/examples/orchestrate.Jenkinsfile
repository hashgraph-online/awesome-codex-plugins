// Requires pipeline-build-step. Set known, reviewed job names before execution.
// Do not hold a node/executor while waiting for downstream jobs.
def requireSuccess = { jobName ->
    def result = build job: jobName, wait: true, propagate: true
    if (result.result != 'SUCCESS') { error("Check did not succeed: ${jobName} (${result.result})") }
}
timeout(time: 20, unit: 'MINUTES') {
    stage('checks') {
        parallel(
            windows: { requireSuccess('team/check-windows') },
            macos: { requireSuccess('team/check-macos') },
            failFast: true
        )
    }
    stage('package') {
        build job: 'team/package', wait: true, propagate: true
    }
}
