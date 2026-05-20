import { fail, redirect } from '@sveltejs/kit';
import bcrypt from 'bcryptjs';
import { createSessionToken } from '$lib/server/auth';
import { sql } from '$lib/server/db';

const BCRYPT_ROUNDS = 12;

export const load = async ({ locals }) => {
	if (locals.user) throw redirect(302, '/');
};

export const actions = {
	default: async ({ request, cookies }) => {
		const data = await request.formData();
		const username = data.get('username') as string;
		const password = data.get('password') as string;

		if (!username || !password) {
			return fail(400, { error: 'Missing credentials' });
		}

		try {
			const rows = await sql`SELECT id, username, password_hash, role FROM admins WHERE username = ${username} LIMIT 1`;

			if (rows.length === 0) {
				const count = await sql`SELECT COUNT(*) as cnt FROM admins`;
				if (Number(count[0].cnt) === 0) {
					const hash = await bcrypt.hash(password, BCRYPT_ROUNDS);
					const created = await sql`INSERT INTO admins (username, password_hash, role) VALUES (${username}, ${hash}, 'admin') RETURNING id, username, role`;
					const user = created[0];
					const token = await createSessionToken({ id: user.id, username: user.username, role: user.role });
					cookies.set('auth_token', token, {
						path: '/', httpOnly: true, sameSite: 'strict', secure: false, maxAge: 28800,
					});
					return { success: true };
				}
				return fail(400, { error: 'Invalid username or password' });
			}

			const user = rows[0];
			const valid = await bcrypt.compare(password, user.password_hash);
			if (!valid) {
				return fail(400, { error: 'Invalid username or password' });
			}

			const token = await createSessionToken({ id: user.id, username: user.username, role: user.role || 'admin' });

			cookies.set('auth_token', token, {
				path: '/', httpOnly: true, sameSite: 'strict', secure: false, maxAge: 28800,
			});

			return { success: true };
		} catch (err) {
			console.error('Login error:', err);
			return fail(500, { error: 'Internal server error' });
		}
	},
};
