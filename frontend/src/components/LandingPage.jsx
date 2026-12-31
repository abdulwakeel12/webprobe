
function LandingPage({
  onLogin,
  onRegister,
  authenticated = false,
}) {
  const Wrapper = authenticated ? 'div' : 'main'

  return (
    <Wrapper className={authenticated ? 'workspace-home' : 'landing-page'}>
      {!authenticated && (
        <header className="landing-header">
          <h1>WebProbe</h1>

          <div className="landing-actions">
            <button
              className="secondary-button"
              onClick={onLogin}
            >
              Sign in
            </button>

            <button onClick={onRegister}>
              Register
            </button>
          </div>
        </header>
      )}

      <section className="landing-section">
        <h2>What is WebProbe?</h2>

        <p>
          WebProbe is an automated website testing platform
          with 25 checks across 8 testing categories.
          Available checks depend on the target website.
        </p>

        <p>
          It helps developers identify website availability,
          performance, security and other website health issues.
        </p>
      </section>

      <section className="landing-section">
        <h2>How to use WebProbe</h2>

        <div className="landing-steps">
          <article>
            <span>01</span>
            <h3>Create an account</h3>
            <p>
              {authenticated
                ? 'You are signed in to your workspace.'
                : 'Register and sign in to your workspace.'}
            </p>
          </article>

          <article>
            <span>02</span>
            <h3>Create a project</h3>
            <p>Enter a project name and website URL.</p>
          </article>

          <article>
            <span>03</span>
            <h3>Run a test</h3>
            <p>Start automated website health testing.</p>
          </article>

          <article>
            <span>04</span>
            <h3>Review results</h3>
            <p>Explore your latest website test report.</p>
          </article>
        </div>
      </section>

      <footer className="landing-footer">
        <p>WebProbe — Automated Website Testing Platform</p>

        <a
          href="https://github.com/abdulwakeel12/webprobe"
          target="_blank"
          rel="noopener noreferrer"
        >
          GitHub Repository
        </a>
      </footer>
    </Wrapper>
  )
}

export default LandingPage
