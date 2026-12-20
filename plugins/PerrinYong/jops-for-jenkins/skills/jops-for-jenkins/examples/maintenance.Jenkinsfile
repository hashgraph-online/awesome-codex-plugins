// Scripted Pipeline: replace the smoke checks with reviewed project commands.
// No SCM credentials, deployment, tool downloads or arbitrary user command input.
def failCheck = false
node('jops-worker') {
    timeout(time: 3, unit: 'MINUTES') {
        withEnv(['BUILD_FLAVOR=smoke']) {
            stage('environment') {
                if (!env.CI_SITE || !env.JAVA_HOME || env.TOOLCHAIN_CHANNEL != 'stable') {
                    error('Required global/node environment is missing')
                }
                echo "NODE=${env.NODE_NAME}; SITE=${env.CI_SITE}; FLAVOR=${env.BUILD_FLAVOR}"
                if (isUnix()) {
                    sh '"$JAVA_HOME/bin/java" -version'
                } else {
                    bat '@"%JAVA_HOME%\\bin\\java.exe" -version'
                }
            }
            stage('check') {
                def failure = failCheck ? '<failure message="MAINTENANCE_CHECK_FAILED">controlled acceptance failure</failure>' : ''
                writeFile file: 'smoke.xml', text: "<testsuite name=\"maintenance\" tests=\"1\" failures=\"${failCheck ? 1 : 0}\"><testcase classname=\"environment\" name=\"smoke\">${failure}</testcase></testsuite>"
                junit testResults: 'smoke.xml', keepLongStdio: false
                archiveArtifacts artifacts: 'smoke.xml', fingerprint: false
                if (failCheck) { error('MAINTENANCE_CHECK_FAILED') }
                echo 'MAINTENANCE_CHECK_PASSED'
            }
        }
    }
}
