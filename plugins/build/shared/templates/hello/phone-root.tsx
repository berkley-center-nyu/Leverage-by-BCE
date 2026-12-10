// Build hello screen: the app's root page in the web preview. Build's page script wrote this file. Keep the
// build-id line: it is the product marker, so another app on the same address is never looked at as this one.
import { ScrollViewStyleReset } from 'expo-router/html';
import type { PropsWithChildren } from 'react';

export default function Root({ children }: PropsWithChildren) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta httpEquiv="X-UA-Compatible" content="IE=edge" />
        <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no" />
        <meta name="build-id" content="{{build_id}}" />
        <ScrollViewStyleReset />
      </head>
      <body>{children}</body>
    </html>
  );
}
