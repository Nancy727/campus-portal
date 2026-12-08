// Main CI/CD pipeline: build -> Trivy gate -> push -> blue-green deploy -> smoke test
pipeline {
  agent any
  options {
    timestamps()
    disableConcurrentBuilds()
    buildDiscarder(logRotator(numToKeepStr: '20'))
  }
  environment {
    APP_IMAGE = 'campus-portal'
    TAG = "${env.BUILD_NUMBER}"
  }
  stages {
    stage('Build image') {
      steps {
        sh 'docker build -t $APP_IMAGE:$TAG -t $APP_IMAGE:latest app/'
      }
    }

    stage('Trivy: image scan') {
      steps {
        // Full HIGH+CRITICAL report as an artifact; the build fails only on fixable CRITICAL CVEs.
        sh '''
          trivy image --no-progress --ignore-unfixed --severity HIGH,CRITICAL -o trivy-image.txt $APP_IMAGE:$TAG
          trivy image --no-progress --ignore-unfixed --severity CRITICAL --exit-code 1 $APP_IMAGE:$TAG
        '''
      }
      post { always { archiveArtifacts artifacts: 'trivy-image.txt', allowEmptyArchive: true } }
    }

    stage('Trivy: IaC scan') {
      steps {
        // Report-only: public port 80 is intentional, so this stage doesn't block.
        sh 'trivy config --severity HIGH,CRITICAL --exit-code 0 -o trivy-iac.txt infra/'
      }
      post { always { archiveArtifacts artifacts: 'trivy-iac.txt', allowEmptyArchive: true } }
    }

    stage('Push to Docker Hub') {
      when { expression { return env.SKIP_PUSH != 'true' } }
      steps {
        withCredentials([usernamePassword(credentialsId: 'dockerhub',
                         usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
          sh '''
            echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
            docker tag $APP_IMAGE:$TAG $DH_USER/$APP_IMAGE:$TAG
            docker push $DH_USER/$APP_IMAGE:$TAG
            docker logout
          '''
        }
      }
    }

    stage('Blue-green deploy') {
      steps {
        sh 'bash deploy/deploy.sh $APP_IMAGE:$TAG'
      }
    }

    stage('Smoke test') {
      steps {
        sh 'docker run --rm --network campus curlimages/curl:8.11.0 -fsS -o /dev/null -w "HTTP %{http_code} in %{time_total}s\\n" http://campus-nginx/'
      }
    }
  }
  post {
    success { echo "Deployed ${env.APP_IMAGE}:${env.TAG}" }
    failure { echo 'Pipeline failed. The previous colour is still serving traffic.' }
  }
}
