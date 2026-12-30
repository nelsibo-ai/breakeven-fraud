import axios from 'axios';

const URL_API = 'http://localhost:8000/fraud/api/';

const getCSRFToken = () => {
  return document.cookie
    .split('; ')
    .find((row) => row.startsWith('csrftoken='))
    ?.split('=')[1];
};

// Every request sends the session cookie. POST, PUT and DELETE also need the CSRF token.
const config = () => ({
  withCredentials: true,
  headers: { 'X-CSRFToken': getCSRFToken() },
});

export const apiGet = (path) => axios.get(URL_API + path, { withCredentials: true });
export const apiPost = (path, data) => axios.post(URL_API + path, data, config());
export const apiPut = (path, data) => axios.put(URL_API + path, data, config());
export const apiDelete = (path) => axios.delete(URL_API + path, config());

export const errorMessage = (err) => {
  if (!err.response) return 'The server did not answer. Check that Django is running.';
  return err.response.data?.msg || 'The request failed.';
};
