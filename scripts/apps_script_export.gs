/**
 * LukesStuff — Google Apps Script Read-Only Exporter (Phase 2)
 *
 * Why Apps Script?
 * - Zero Google Cloud Console / OAuth app setup.
 * - Runs free on a Google-hosted timer (even when your PC is asleep).
 * - Exports ONLY metadata + plaintext (no HTML/CSS bloat) into Drive folder "LukesStuff_Sync"
 *   as `emails.json` and `sent.json`.
 * - Later you can also allow label/draft writes with GmailApp — still never auto-sending.
 *
 * Setup (2 minutes):
 * 1. Open https://script.google.com -> New project -> paste this file.
 * 2. Run `exportLukesStuffSync()` once to authorize read-only access and create the files.
 * 3. Add a Time-driven trigger (e.g. every 30 minutes) pointing to `exportLukesStuffSync`.
 * 4. Copy (or sync with Google Drive for Desktop) `emails.json` and `sent.json` into `c:\Scripts\LukesStuff\data\`.
 */

const SYNC_FOLDER_NAME = 'LukesStuff_Sync';
const INBOX_DAYS = 7;
const MAX_THREADS = 60;

function exportLukesStuffSync() {
  const account = Session.getActiveUser().getEmail().toLowerCase();
  const folder = getOrCreateFolder_(SYNC_FOLDER_NAME);

  const inboxQuery = `newer_than:${INBOX_DAYS}d -in:spam -in:trash`;
  const sentQuery  = `in:sent newer_than:${INBOX_DAYS}d`;

  const emails = collectMessages_(inboxQuery, account, false);
  const sent   = collectMessages_(sentQuery, account, true);

  upsertJsonFile_(folder, 'emails.json', emails);
  upsertJsonFile_(folder, 'sent.json', sent);
}

function collectMessages_(query, account, isSent) {
  const threads = GmailApp.search(query, 0, MAX_THREADS);
  const out = [];
  for (const thread of threads) {
    const labels = thread.getLabels().map(l => l.getName());
    const msgs = thread.getMessages();
    const hasLukeReply = msgs.some(m => (m.getFrom() || '').toLowerCase().includes(account));
    const target = isSent ? msgs[msgs.length - 1] : msgs[msgs.length - 1];
    if (!target) continue;

    const plain = (target.getPlainBody() || '').slice(0, isSent ? 2000 : 600);
    const hasUnsub = Boolean(target.getHeader('List-Unsubscribe'));
    out.push({
      message_id: target.getId(),
      thread_id: thread.getId(),
      account: account,
      sender: target.getFrom(),
      recipient: target.getTo(),
      subject: target.getSubject(),
      snippet: plain,
      sent_text: isSent ? plain : '',
      labels: labels,
      has_luke_reply: hasLukeReply,
      has_list_unsubscribe: hasUnsub,
      received_at: target.getDate().toISOString(),
    });
  }
  return out;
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
