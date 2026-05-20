import { SignJWT, jwtVerify } from 'jose';

const secret = new TextEncoder().encode(process.env.JWT_SECRET || 'change-me-to-a-32-byte-secret!');

export async function createSessionToken(user: { id: string; username: string; role: string }) {
	return new SignJWT({ sub: user.id, name: user.username, role: user.role })
		.setProtectedHeader({ alg: 'HS256' })
		.setIssuedAt()
		.setExpirationTime('8h')
		.sign(secret);
}

export async function verifySessionToken(token: string) {
	try {
		const { payload } = await jwtVerify(token, secret);
		return payload;
	} catch {
		return null;
	}
}
