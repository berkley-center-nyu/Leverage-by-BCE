// Build hello screen. Build's page script wrote this file for the eyes check; /build-make builds the app from here.
import { useEffect, useState } from 'react';
import { Platform, StyleSheet, Text, View } from 'react-native';

const CODE = {{codes}};

function heading() {
  const loc = window.location;
  const shift = ((loc.protocol.length * 31 + (Number(loc.port) || 0)) % 89) + 7;
  return String.fromCharCode(...CODE.map((c, i) => c - shift - (i % 7)));
}

export default function HomeScreen() {
  const [title, setTitle] = useState('Loading the hello screen');
  const [note, setNote] = useState('If this line stays, open this app in the web preview, on {{seen_at}}.');
  useEffect(() => {
    // Set once the page has loaded, never while the server renders it, so the two never disagree.
    if (Platform.OS === 'web' && typeof window !== 'undefined' && window.location) {
      setTitle(heading());
      setNote('{{done_note}}');
    }
  }, []);
  return (
    <View style={styles.page}>
      <Text accessibilityRole="header" style={styles.title}>{title}</Text>
      <Text style={styles.note}>{note}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, padding: 32, justifyContent: 'center', backgroundColor: '#fafaf7' },
  title: { fontSize: 28, fontWeight: '600', color: '#1d1d1f', marginBottom: 12 },
  note: { fontSize: 16, lineHeight: 24, color: '#1d1d1f' },
});
