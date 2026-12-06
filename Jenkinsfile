pipeline {
  agent any
  options { timestamps(); disableConcurrentBuilds(); timeout(time: 45, unit: 'MINUTES'); skipDefaultCheckout(true) }
  triggers { pollSCM('H/5 * * * *'); cron('H H * * *') }
  parameters {
    booleanParam(name: 'TECHNICAL_ONLY', defaultValue: true, description: 'Isolated smoke only; never release approval')
    booleanParam(name: 'INJECT_FAILURE', defaultValue: false, description: 'Controlled genuine failure; later deployment/promotion must be skipped')
    string(name: 'REGISTRY', defaultValue: 'localhost:5001/idea-p4', description: 'Test-loopback registry or configured authenticated registry prefix')
    string(name: 'QUALITY_DIR', defaultValue: '.runtime/p4/quality', description: 'Mounted actual human-approved dataset/corpus/baseline directory')
    string(name: 'KUBE_CREDENTIAL_ID', defaultValue: 'idea-p4-kubeconfig', description: 'Secret-file credential, isolated cluster only')
    string(name: 'REGISTRY_CREDENTIAL_ID', defaultValue: 'idea-p4-registry', description: 'Username/password credential for non-loopback registries')
  }
  stages {
    stage('Checkout') { steps { checkout scm; script { env.IMAGE_SHA = sh(script: 'git rev-parse HEAD', returnStdout: true).trim() } } }
    stage('Test and validate') { steps {
      script { if (params.INJECT_FAILURE || env.JOB_BASE_NAME == 'phase4-failure-guard') { sh 'python -m eval.delivery reject-provisional' } }
      sh 'python scripts/check_foundation.py'
      sh 'python -m scripts.ci_scope lint'
      sh 'python -m scripts.ci_scope types'
      sh 'python scripts/export_schemas.py --check'
      sh 'python -m pytest -q --junitxml=.runtime/p4/junit.xml'
      sh 'python -m eval.agentops --output .runtime/p4/faults.json'
    } }
    stage('Nightly and release quality') {
      when { expression { !params.TECHNICAL_ONLY || currentBuild.getBuildCauses('hudson.triggers.TimerTrigger$TimerTriggerCause').size() > 0 } }
      steps { sh 'python -m eval.delivery quality --directory "$QUALITY_DIR" --output .runtime/p4/retrieval-release.json' }
    }
    stage('Build SHA images') { steps { sh 'python -m eval.delivery build --registry "$REGISTRY" --sha "$IMAGE_SHA"' } }
    stage('Push configured registry') { steps { script {
      if (params.REGISTRY.startsWith('localhost:5001/')) {
        sh 'python -m eval.delivery push --registry "$REGISTRY" --sha "$IMAGE_SHA"'
      } else {
        withCredentials([usernamePassword(credentialsId: params.REGISTRY_CREDENTIAL_ID, usernameVariable: 'REGISTRY_USER', passwordVariable: 'REGISTRY_PASSWORD')]) {
          sh 'set +x; printf "%s" "$REGISTRY_PASSWORD" | docker login "${REGISTRY%%/*}" --username "$REGISTRY_USER" --password-stdin'
          try { sh 'python -m eval.delivery push --registry "$REGISTRY" --sha "$IMAGE_SHA"' }
          finally { sh 'docker logout "${REGISTRY%%/*}"' }
        }
      }
    } } }
    stage('Deploy isolated Kubernetes') { steps {
      script {
        if (params.TECHNICAL_ONLY) {
          sh 'python -m eval.delivery deploy --registry "$REGISTRY" --sha "$IMAGE_SHA"'
          sh 'python -m eval.delivery smoke --output .runtime/p4/kubernetes-smoke.json'
        } else {
          withCredentials([file(credentialsId: params.KUBE_CREDENTIAL_ID, variable: 'KUBECONFIG')]) {
            sh 'python -m eval.delivery deploy --registry "$REGISTRY" --sha "$IMAGE_SHA"'
            sh 'python -m eval.delivery smoke --output .runtime/p4/kubernetes-smoke.json'
          }
        }
      }
    } }
    stage('Promotion') {
      when { expression { !params.TECHNICAL_ONLY } }
      steps { sh 'python -m eval.delivery quality --directory "$QUALITY_DIR" --output .runtime/p4/promotion.json' }
    }
  }
  post { always { junit allowEmptyResults: true, testResults: '.runtime/p4/junit.xml'; archiveArtifacts artifacts: '.runtime/p4/*.json', allowEmptyArchive: true } }
}
