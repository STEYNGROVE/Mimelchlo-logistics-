const { chromium } = require('playwright');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({
    headless: true
  });

  try {
    const page = await browser.newPage({
      viewport: {width: 390, height: 844}
    });

    const saved = new Set();
    let requests = 0;

    await page.route('**/api/prospects', async route => {
      if (route.request().method() === 'GET') {
        return route.fulfill({
          json: {prospects: [], counts: []}
        });
      }

      requests++;

      const body = route.request().postDataJSON();

      assert.equal(body.action, 'create');
      assert.equal(body.estimateCents, null);
      assert.equal(body.contact, undefined);

      const key = body.business + body.source;

      if (body.business === 'Failure fixture') {
        return route.fulfill({
          status: 500,
          json: {error: 'Test failure'}
        });
      }

      const duplicate = saved.has(key);
      saved.add(key);

      return route.fulfill({
        status: duplicate ? 409 : 201,
        json: duplicate
          ? {error: 'Duplicate'}
          : {id: String(saved.size)}
      });
    });

    await page.goto(
      'http://127.0.0.1:8766/prospects.html'
    );

    const record = {
      action: 'create',
      business: 'Synthetic test prospect',
      source: 'https://example.com/',
      summary: 'Browser test fixture',
      industry: 'agriculture',
      location: 'Bethlehem',
      requirement: 'Synthetic freight research',
      estimateCents: null
    };

    const button = page.getByRole('button', {
      name: 'Import researched prospects'
    });

    async function upload(records, accept = true) {
      await page.locator('input[type=file]').setInputFiles({
        name: 'test.json',
        mimeType: 'application/json',
        buffer: Buffer.from(JSON.stringify(records))
      });

      const handler = dialog => accept
        ? dialog.accept()
        : dialog.dismiss();

      page.on('dialog', handler);

      try {
        await button.click();

        await page.waitForFunction(() =>
          !Array.from(document.querySelectorAll('button'))
            .find(b => b.textContent ===
              'Import researched prospects').disabled
        );
      } finally {
        page.off('dialog', handler);
      }
    }

    async function expectText(text) {
      await page.getByText(text, {
        exact: false
      }).first().waitFor();
    }

    await upload([record]);
    await expectText('Created: 1');
    assert.equal(saved.size, 1);
    assert.equal(requests, 1);
    console.log('PASS: Successful prospect import');

    await upload([record]);
    await expectText('Duplicates: 1');
    assert.equal(saved.size, 1);
    assert.equal(requests, 2);
    console.log('PASS: Duplicate protection');

    await upload([{...record, estimateCents: 5000}]);
    await expectText('Invalid research-only import');
    assert.equal(requests, 2);
    console.log('PASS: Unverified valuation rejected');

    await upload([{...record, contact: 'test contact'}]);
    await expectText('Invalid research-only import');
    assert.equal(requests, 2);
    console.log('PASS: Unauthorized contact rejected');

    await upload([record], false);
    assert.equal(requests, 2);
    console.log('PASS: Cancelled import sends nothing');

    await upload([{
      ...record,
      business: 'Failure fixture'
    }]);

    await expectText('Failed: 1');
    assert.equal(requests, 3);
    console.log('PASS: API failure handled');

    await upload([]);
    await expectText('Expected 1–100 prospects');
    assert.equal(requests, 3);
    console.log('PASS: Empty import rejected');

    console.log('ALL 7 IMPORT BROWSER TESTS PASSED');

  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
