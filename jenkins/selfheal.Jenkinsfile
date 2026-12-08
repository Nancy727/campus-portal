// Self-healing job. Grafana alert -> POST http://jenkins:8080/generic-webhook-trigger/invoke?token=campus-selfheal
// Run this job once manually so Jenkins registers the trigger.
pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds() }
  triggers {
    GenericTrigger(
      genericVariables: [[key: 'alert_status', value: '$.status', defaultValue: 'firing']],
      token: 'campus-selfheal',
      causeString: 'Grafana alert: $alert_status',
      printContributedVariables: true
    )
  }
  stages {
    stage('Heal') {
      when { expression { return (env.alert_status ?: 'firing') == 'firing' } }
      steps { sh 'bash deploy/selfheal.sh' }
    }
  }
}
