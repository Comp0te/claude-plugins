import { useState } from "react";
import { FlatList, Text } from "react-native";
import { fetchMessages, type Message } from "../api/messages";
import { useMountEffect } from "../hooks/useMountEffect";

const keyOf = (m: Message) => m.id;
const renderMessage = ({ item }: { item: Message }) => <Text>{item.subject}</Text>;

export function Inbox() {
  const [messages, setMessages] = useState<Message[]>([]);

  useMountEffect(() => {
    void fetchMessages().then(setMessages);
  });

  return <FlatList data={messages} keyExtractor={keyOf} renderItem={renderMessage} />;
}
