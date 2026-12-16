export const SEED_CHECK_INDICES = [3, 11, 19] as const;

export function getPasswordStrength(password: string): {
  score: 0 | 1 | 2 | 3 | 4;
  label: string;
} {
  let score = 0;
  if (password.length >= 10) score += 1;
  if (/[A-ZА-Я]/.test(password) && /[a-zа-я]/.test(password)) score += 1;
  if (/\d/.test(password)) score += 1;
  if (/[^a-zA-Z0-9а-яА-Я]/.test(password)) score += 1;

  const labels = ['Очень слабый', 'Слабый', 'Средний', 'Надёжный', 'Отличный'];
  return { score: score as 0 | 1 | 2 | 3 | 4, label: labels[score] };
}

export function verifySeedCheckWords(
  words: string[],
  answers: { w3: string; w11: string; w19: string },
): boolean {
  if (words.length !== 24) return false;
  return (
    words[2].toLowerCase() === answers.w3.trim().toLowerCase() &&
    words[10].toLowerCase() === answers.w11.trim().toLowerCase() &&
    words[18].toLowerCase() === answers.w19.trim().toLowerCase()
  );
}

export function validateImportSecret(secret: string): { valid: boolean; reason?: string } {
  const clean = secret.trim();
  if (!clean) return { valid: false, reason: 'Вставьте 24 слова или spending key' };
  const words = clean.split(/\s+/);
  if (words.length === 24) return { valid: true };
  if (clean.length > 40 && words.length === 1 && !clean.startsWith('zxviews')) {
    return { valid: true };
  }
  return {
    valid: false,
    reason: 'Ожидается 24 слова seed-фразы или валидный spending key',
  };
}