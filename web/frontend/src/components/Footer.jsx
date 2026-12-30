import { Container } from 'reactstrap';

function Footer() {
  return (
    <footer className="site-footer">
      <Container className="d-flex flex-wrap justify-content-between gap-2">
        <span><span className="notranslate" translate="no">Nelson Lemos</span>, Data Science student at ISCTE</span>
        <a href="https://github.com/nelsibo-ai" target="_blank" rel="noreferrer" className="notranslate" translate="no">
          github.com/nelsibo-ai
        </a>
      </Container>
    </footer>
  );
}

export default Footer;
