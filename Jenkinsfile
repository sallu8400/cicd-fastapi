// This file tells Jenkins what to do after a push, and in which order.
// If one stage fails, the next stages do not run. So bad code is never deployed.
//
//   any other branch -> Test only
//   dev              -> Test + Build + Deploy to STAGING    (port 8091)
//   main             -> Test + Build + Deploy to PRODUCTION (port 8090)
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds() // never run two deploys of one branch together
        timeout(time: 20, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        // Example: build 7 of dev -> images shop-api:dev-7 and shop-web:dev-7
        IMAGE_TAG = "${env.BRANCH_NAME}-${env.BUILD_NUMBER}"
    }

    stages {
        stage('Test') { // CI
            // cacheonly = run the tests but save no image. dev and main can build at the same
            // time, and two builds must not save an image with the same name.
            parallel {
                stage('API') {
                    steps { sh 'docker build --progress=plain --target test --output type=cacheonly api' }
                }
                stage('Frontend') {
                    steps { sh 'docker build --progress=plain --target test --output type=cacheonly frontend' }
                }
            }
        }

        stage('Build Images') {
            when { anyOf { branch 'dev'; branch 'main' } }
            steps {
                sh 'docker build --target production -t shop-api:$IMAGE_TAG api'
                sh 'docker build --target production -t shop-web:$IMAGE_TAG frontend'
            }
        }

        stage('Deploy to Staging') { // CD
            when { branch 'dev' }
            environment {
                COMPOSE_PROJECT_NAME = 'shop-staging' // own containers, own database
                WEB_PORT             = '8091'
                DB_PASSWORD          = credentials('staging-db-password') // from Jenkins, not from code
            }
            steps { sh 'sh deploy/deploy.sh' }
        }

        stage('Deploy to Production') { // CD
            when { branch 'main' }
            environment {
                COMPOSE_PROJECT_NAME = 'shop-prod'
                WEB_PORT             = '8090'
                DB_PASSWORD          = credentials('production-db-password')
            }
            steps { sh 'sh deploy/deploy.sh' }
        }
    }

    post {
        success { echo "PASS: ${env.IMAGE_TAG}" }
        failure { echo 'FAIL: open the red stage above and read its log' }
    }
}
