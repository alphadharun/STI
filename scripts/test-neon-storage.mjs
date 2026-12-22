import { Files } from "files-sdk";
import { neon } from "files-sdk/neon";

const bucket = "uploads";
const key = "smoke-test/hello-neon.txt";
const payload = `Hello from Neon Object Storage! Uploaded at ${new Date().toISOString()}\n`;

const files = new Files({ adapter: neon({ bucket }) });

console.log(`Bucket: ${bucket}`);
console.log(`Endpoint: ${process.env.AWS_ENDPOINT_URL_S3 || "(missing)"}`);
console.log(`Region: ${process.env.AWS_REGION || "(missing)"}`);
console.log(`Credentials set: ${Boolean(process.env.AWS_ACCESS_KEY_ID && process.env.AWS_SECRET_ACCESS_KEY)}`);

// 1. Upload
await files.upload(key, payload, { contentType: "text/plain; charset=utf-8" });
console.log(`\nUploaded: ${key}`);

// 2. List
const listed = await files.list({ prefix: "" });
console.log("\nBucket listing:");
console.log(JSON.stringify(listed, null, 2));

// 3. Read back
const downloaded = await files.download(key);
const content = await downloaded.text();
console.log("\nRead back contents:");
console.log(content);
