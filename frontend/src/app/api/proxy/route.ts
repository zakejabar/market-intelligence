import { NextRequest, NextResponse } from 'next/server';

export async function POST(request: NextRequest) {
    try {
        const formData = await request.formData();

        // Forward to n8n webhook
        // Note: In production, this URL should be in an environment variable
        const N8N_WEBHOOK_URL = 'https://n8n.internaltools.biz/webhook-test/upload';

        const response = await fetch(N8N_WEBHOOK_URL, {
            method: 'POST',
            body: formData,
        });

        if (!response.ok) {
            return NextResponse.json(
                { error: `n8n responded with ${response.status}` },
                { status: response.status }
            );
        }

        const data = await response.json();
        return NextResponse.json(data);

    } catch (error) {
        console.error('Proxy error:', error);
        return NextResponse.json(
            { error: 'Failed to forward request to n8n' },
            { status: 500 }
        );
    }
}
