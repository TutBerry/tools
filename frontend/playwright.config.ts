import { defineConfig, devices } from '@playwright/test';
export default defineConfig({
  testDir: './tests/e2e',
  fullyParallel: false,
  workers: 1,
  reporter: [['list'], ['html', {open:'never'}]],
  use: {...devices['Desktop Chrome'],baseURL:process.env.WEB_URL??'http://127.0.0.1:8081',trace:'retain-on-failure',screenshot:'only-on-failure'},
});
