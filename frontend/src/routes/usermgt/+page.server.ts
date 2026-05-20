import { fail, redirect, error } from '@sveltejs/kit';
import bcrypt from 'bcryptjs';
import { sql } from '$lib/server/db';

const BCRYPT_ROUNDS = 12;

export const load = async ({ locals }) => {
	if (!locals.user || locals.user.role !== 'admin') throw redirect(302, '/');
	try {
		const rows = await sql`SELECT id, username, created_at FROM admins ORDER BY created_at DESC`;
		return { users: rows.map((r: any) => ({ ...r, role: 'admin' })) };
	} catch (e) {
		console.error('Users load error:', e);
		throw error(500, 'Failed to load users');
	}
};

export const actions = {
	create: async ({ request }) => {
		const data = await request.formData();
		const username = data.get('username') as string;
		const password = data.get('password') as string;

		if (!username || !password || password.length < 4) {
			return fail(400, { error: 'Invalid username or password (min 4 chars)' });
		}

		try {
			const hash = await bcrypt.hash(password, BCRYPT_ROUNDS);
			await sql`INSERT INTO admins (username, password_hash) VALUES (${username}, ${hash})`;
			return { success: true };
		} catch {
			return fail(400, { error: 'Username already exists' });
		}
	},

	delete: async ({ request }) => {
		const data = await request.formData();
		const id = data.get('id') as string;
		if (!id) return fail(400, { error: 'Missing user ID' });
		try {
			await sql`DELETE FROM admins WHERE id = ${id} AND username != 'admin'`;
			return { success: true };
		} catch (e) {
			console.error('Delete user error:', e);
			return fail(500, { error: 'Failed to delete user' });
		}
	},
};
