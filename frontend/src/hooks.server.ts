import { verifySessionToken } from '$lib/server/auth';
import type { Handle } from '@sveltejs/kit';

export const handle: Handle = async ({ event, resolve }) => {
	const token = event.cookies.get('auth_token');

	if (!token) {
		event.locals.user = null;
	} else {
		const payload = await verifySessionToken(token);
		if (payload) {
			event.locals.user = {
				id: payload.sub as string,
				username: payload.name as string,
				role: (payload.role as string) || 'admin',
			};
		} else {
			event.cookies.delete('auth_token', { path: '/' });
			event.locals.user = null;
		}
	}

	return resolve(event);
};
