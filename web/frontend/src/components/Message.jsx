import { Link } from 'react-router-dom';

function Message({ text, login }) {
  return (
    <>
      <p>{text}</p>
      <Link to={login ? '/login' : '/'}>{login ? 'Go to login' : 'Back to the results'}</Link>
    </>
  );
}

export default Message;
