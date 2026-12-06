// Credentials are runtime-only; fail closed without an actual local admin secret.
import jenkins.model.Jenkins
import hudson.security.HudsonPrivateSecurityRealm
import hudson.security.FullControlOnceLoggedInAuthorizationStrategy
import hudson.security.csrf.DefaultCrumbIssuer

def instance = Jenkins.get()
def user = System.getenv('P4_JENKINS_USER')
def password = System.getenv('P4_JENKINS_PASSWORD')
if (!user || !password || password.length() < 32) {
    throw new IllegalStateException('Configure runtime-only strong Jenkins admin credentials')
}
def realm = new HudsonPrivateSecurityRealm(false)
realm.createAccount(user, password)
instance.setSecurityRealm(realm)
def authorization = new FullControlOnceLoggedInAuthorizationStrategy()
authorization.setAllowAnonymousRead(false)
instance.setAuthorizationStrategy(authorization)
instance.setCrumbIssuer(new DefaultCrumbIssuer(true))
instance.setUsageStatistics(false)
// One trusted project executor. Never run untrusted PRs or expose the controller publicly.
instance.setNumExecutors(1)
instance.save()
