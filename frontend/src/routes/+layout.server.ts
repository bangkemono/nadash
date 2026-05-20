import { redirect } from '@sveltejs/kit';

export const load = async ({ locals, url }) => {
	const isLoginPath = url.pathname === '/login';
	if (!locals.user && !isLoginPath) throw redirect(302, '/login');
	if (locals.user && isLoginPath) throw redirect(302, '/');
	return { user: locals.user };
};
