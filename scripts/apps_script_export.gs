/**
 * LukesStuff — Google Apps Script Read-Only Exporter (Phase 2)
 *
 * Why Apps Script?
 * - Zero Google Cloud Console / OAuth app setup.
 * - Runs free on a Google-hosted timer (even when your PC is asleep).
 * - Exports ONLY metadata + cleaned plaintext (no HTML/CSS bloat, no quoted reply chains)
 *   into Drive folder "LukesStuff_Sync" as `emails.json` and `sent.json`.
 * - Later you can also allow label/draft writes with GmailApp — still never auto-sending.
 *
 * Fix (2026-12-30):
 * - Separate `SENT_DAYS = 180` from `INBOX_DAYS = 7` so `sent.json` captures real
 *   Sent mail even during quiet 30-day windows (previously returned `[]` / 2 bytes).
 * - Picks the latest message actually sent FROM the user's account (not the other
 *   person's reply) and strips quoted reply chains + HTML leftovers.
 *
 * Setup (2 minutes):
 * 1. Open https://script.google.com -> paste this updated file into your project.
 * 2. Run `exportLukesStuffSync()` once to refresh `emails.json` and `sent.json`.
 * 3. Confirm your Time-driven trigger runs every 30 min (or hourly) on `exportLukesStuffSync`.
 * 4. Copy (or sync with Google Drive for Desktop) `emails.json` and `sent.json` into `c:\Scripts\LukesStuff\data\`.
 */

const SYNC_FOLDER_NAME = 'LukesStuff_Sync';
const INBOX_DAYS = 7;
const SENT_DAYS = 180;
const MAX_INBOX_THREADS = 60;
const MAX_SENT_THREADS = 100;

function exportLukesStuffSync() {
  const account = Session.getActiveUser().getEmail().toLowerCase();
  const folder = getOrCreateFolder_(SYNC_FOLDER_NAME);

  const inboxQuery = `newer_than:${INBOX_DAYS}d -in:spam -in:trash`;
  const sentQuery  = `in:sent newer_than:${SENT_DAYS}d -in:spam -in:trash`;

  const emails = collectMessages_(inboxQuery, account, false, MAX_INBOX_THREADS);
  const sent   = collectMessages_(sentQuery, account, true, MAX_SENT_THREADS);

  upsertJsonFile_(folder, 'emails.json', emails);
  upsertJsonFile_(folder, 'sent.json', sent);
  Logger.log(`LukesStuff_Sync complete for ${account}: emails=${emails.length}, sent=${sent.length}`);
}

function collectMessages_(query, account, isSent, maxThreads) {
  const threads = GmailApp.search(query, 0, maxThreads);
  const out = [];
  for (const thread of threads) {
    const labels = thread.getLabels().map(l => l.getName());
    const msgs = thread.getMessages();
    if (!msgs.length) continue;

    const hasLukeReply = msgs.some(m => (m.getFrom() || '').toLowerCase().includes(account));

    // For Sent exports, pick the MOST RECENT message actually sent FROM Luke.
    let target = msgs[msgs.length - 1];
    if (isSent) {
      target = null;
      for (let i = msgs.length - 1; i >= 0; i--) {
        if ((msgs[i].getFrom() || '').toLowerCase().includes(account)) {
          target = msgs[i];
          break;
        }
      }
      if (!target) continue;
    }

    const rawBody = target.getPlainBody() || stripHtml_(target.getBody() || '');
    const cleaned = isSent ? stripQuotedReply_(rawBody).slice(0, 2000) : rawBody.trim().slice(0, 600);
    if (isSent && !cleaned) continue;

    const hasUnsub = Boolean(target.getHeader('List-Unsubscribe'));
    out.push({
      message_id: target.getId(),
      thread_id: thread.getId(),
      account: account,
      sender: target.getFrom(),
      recipient: target.getTo(),
      subject: target.getSubject(),
      snippet: cleaned,
      sent_text: isSent ? cleaned : '',
      labels: labels,
      has_luke_reply: hasLukeReply,
      has_list_unsubscribe: hasUnsub,
      received_at: target.getDate().toISOString(),
    });
  }
  return out;
}

/**
 * Remove quoted reply chains, forwarded headers, and leading '>' lines
 * so the HUD Voice Learner analyzes ONLY Luke's own words.
 */
function stripQuotedReply_(text) {
  const normalized = (text || '').replace(/\r\n/g, '\n');
  const lines = normalized.split('\n');
  const kept = [];

  for (const line of lines) {
    const trimmed = line.trim();
    // Stop at standard Gmail / Outlook / Apple Mail reply separators
    if (/^On .+ wrote:\s*$/i.test(trimmed)) break;
    if (/^-{2,}\s*Original Message\s*-{2,}$/i.test(trimmed)) break;
    if (/^-{2,}\s*Forwarded message\s*-{2,}$/i.test(trimmed)) break;
    if (/^From:\s+.+@.+$/i.test(trimmed) && kept.length > 0) break;
    if (trimmed.startsWith('>')) continue;
    kept.push(line);
  }

  return kept.join('\n').replace(/\n{3,}/g, '\n\n').trim();
}

function stripHtml_(html) {
  return (html || '')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<\/p>/gi, '\n\n')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/gi, ' ')
    .replace(/&amp;/gi, '&')
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/\s+\n/g, '\n')
    .replace(/[ \t]{2,}/g, ' ')
    .trim();
}

function getOrCreateFolder_(name) {
  const it = DriveApp.getFoldersByName(name);
  return it.hasNext() ? it.next() : DriveApp.createFolder(name);
}

function upsertJsonFile_(folder, fileName, data) {
  const content = JSON.stringify(data, null, 2);
  const files = folder.getFilesByName(fileName);
  if (files.hasNext()) {
    files.next().setContent(content);
  } else {
    folder.createFile(fileName, content, MimeType.PLAIN_TEXT);
  }
}
